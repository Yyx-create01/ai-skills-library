"""
飞书多维表格数据采集器

从飞书 Bitable 拉取评论/商品数据，映射为标准字段后输出为 CSV，
无缝接入 review-analyzer-v3 的主流程。

认证方式（优先级从高到低）:
  1. 构造函数传入的 config 字典 (app_id / app_secret)
  2. 环境变量 FEISHU_APP_ID / FEISHU_APP_SECRET
  3. 本地配置文件 c:/Users/<User>/.feishu_config.json

用法:
  python main.py --source feishu
  python main.py --source feishu --feishu-base P9L2bZrXbayewqs1QbEc0LaAnhh --feishu-table tblmMBLhbhQ5ExL2
"""

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import pandas as pd

from src.data_fetchers.base import DataFetcher

logger = logging.getLogger(__name__)

# ── Feishu API 常量 ──
FEISHU_AUTH_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
FEISHU_BITABLE_URL = "https://open.feishu.cn/open-apis/bitable/v1/apps/{base_id}/tables/{table_id}/records"
FEISHU_PAGE_SIZE = 500  # 飞书单页最大 500 条
FEISHU_TOKEN_TTL = 3600  # token 有效期 1 小时，提前刷新

# ── 默认字段映射: 飞书字段名 → 标准字段名 ──
# 用户可以覆盖此映射
DEFAULT_FIELD_MAPPING: Dict[str, str] = {
    # 评论内容
    "评论内容": "review_body",
    "评价": "review_body",
    "正文": "review_body",
    "review": "review_body",
    "body": "review_body",
    "text": "review_body",
    "content": "review_body",
    "评价内容": "review_body",
    "客户评价": "review_body",
    # 评分
    "星级": "rating",
    "评分": "rating",
    "rating": "rating",
    "star": "rating",
    "score": "rating",
    "商品评分": "rating",
    # 日期
    "日期": "review_date",
    "时间": "review_date",
    "date": "review_date",
    "time": "review_date",
    "评论时间": "review_date",
    "评价时间": "review_date",
    # 标题
    "标题": "review_title",
    "title": "review_title",
    "评论标题": "review_title",
    # 评论者
    "评论者": "reviewer_name",
    "用户名": "reviewer_name",
    "name": "reviewer_name",
    "author": "reviewer_name",
    "顾客": "reviewer_name",
    # ASIN
    "ASIN": "asin",
    "asin": "asin",
    # 验证购买
    "verified": "verified_purchase",
    "已验证": "verified_purchase",
    "verified_purchase": "verified_purchase",
    # 有帮助数
    "helpful": "helpful_count",
    "有帮助数": "helpful_count",
    "helpful_count": "helpful_count",
    # 变体
    "variant": "variant",
    "变体": "variant",
    "规格": "variant",
    "style": "variant",
    # 其他
    "评论ID": "review_id",
    "review_id": "review_id",
    "reviewer_id": "reviewer_id",
}


class FeishuFetcher(DataFetcher):
    """飞书多维表格数据采集器

    从飞书 Bitable 拉取评论数据，自动映射字段名到标准格式，
    输出为 CSV 文件供下游 pipeline 消费。

    配置参数 (通过 config 字典传入):
        app_id (str):           飞书应用 App ID
        app_secret (str):       飞书应用 App Secret
        base_id (str):          飞书多维表格 Base ID
        table_id (str):         飞书数据表 Table ID
        field_mapping (dict):   自定义字段映射 (飞书列名 → 标准字段名)
        view_id (str):          可选，指定视图 ID
        filter_formula (str):   可选，飞书筛选公式
        output_dir (str):       输出目录，默认 ./output
    """

    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self._app_id: str = ""
        self._app_secret: str = ""
        self._base_id: str = ""
        self._table_id: str = ""
        self._view_id: str = ""
        self._filter_formula: str = ""
        self._field_mapping: Dict[str, str] = {}
        self._output_dir: str = ""
        self._token: str = ""
        self._token_expires_at: float = 0.0

        # 从 config / env / 配置文件 加载凭据
        self._load_credentials()

    # ── 基类接口实现 ──────────────────────────────────────

    def get_name(self) -> str:
        return "飞书多维表格"

    def list_fields(self) -> List[dict]:
        """返回飞书采集器支持的标准字段（与 CsvFetcher 对齐）"""
        return [
            {"name": "review_body", "description": "评论正文内容", "required": True},
            {"name": "rating", "description": "评分/星级 (1-5)", "required": False},
            {"name": "review_date", "description": "评论日期", "required": False},
            {"name": "review_title", "description": "评论标题", "required": False},
            {"name": "reviewer_name", "description": "评论者名称", "required": False},
            {"name": "asin", "description": "商品 ASIN", "required": False},
            {"name": "verified_purchase", "description": "是否为已验证购买", "required": False},
            {"name": "helpful_count", "description": "有帮助的投票数", "required": False},
            {"name": "variant", "description": "商品变体/规格信息", "required": False},
            {"name": "review_id", "description": "评论唯一标识", "required": False},
            {"name": "reviewer_id", "description": "评论者唯一标识", "required": False},
        ]

    def validate_config(self) -> bool:
        """验证飞书连接配置是否有效

        Returns:
            True 如果凭据齐全且能成功获取 token
        """
        if not self._app_id or not self._app_secret:
            logger.warning("飞书 App ID 或 App Secret 未配置")
            return False
        if not self._base_id or not self._table_id:
            logger.warning("飞书 Base ID 或 Table ID 未配置")
            return False
        try:
            token = self._get_token()
            return bool(token)
        except Exception as e:
            logger.warning("飞书 Token 获取失败: %s", e)
            return False

    def fetch(self, asin: str = "", fields: Optional[List[str]] = None,
              site: str = "US", output_name: str = "") -> str:
        """从飞书多维表格拉取数据并输出为标准化 CSV

        Args:
            asin: 可选，按 ASIN 筛选（为空则拉取全表）
            fields: 需要输出的标准字段列表（为空则输出全部可用字段）
            site: 站点代码（飞书模式下未使用，保留接口一致性）
            output_name: 可选输出标识，用于多个飞书表同时导出时避免文件覆盖

        Returns:
            生成的标准化 CSV 文件绝对路径

        Raises:
            RuntimeError: 当飞书 API 调用失败时
            ValueError: 当配置不完整时
        """
        if not self._token:
            self._token = self._get_token()

        print(f"📡 正在从飞书拉取数据...")
        print(f"   Base:  {self._base_id}")
        print(f"   Table: {self._table_id}")

        # 拉取全部记录
        all_records = self._fetch_all_records()
        print(f"   ✅ 共获取 {len(all_records)} 条记录")

        if not all_records:
            raise ValueError("飞书表格返回 0 条记录，请检查 Base ID / Table ID 是否正确")

        # 展平 fields → 行
        rows = self._flatten_records(all_records)

        # 应用 ASIN 筛选
        if asin:
            asin_upper = asin.upper()
            rows = [r for r in rows if str(r.get("asin", "")).upper() == asin_upper]
            print(f"   🔍 按 ASIN 筛选后: {len(rows)} 条")
            if not rows:
                raise ValueError(f"未找到 ASIN={asin} 的记录")

        # 映射为标准字段并保存 CSV
        output_path = self._save_csv(rows, output_name or asin or "feishu_export", fields or [])
        print(f"   📄 CSV 已保存: {output_path}")
        return output_path

    # ── 凭据加载 ──────────────────────────────────────────

    def _load_credentials(self):
        """按优先级加载凭据: config > 环境变量 > 配置文件"""
        # 1. 从构造函数 config 读取
        self._app_id = self._config.get("app_id", "")
        self._app_secret = self._config.get("app_secret", "")
        self._base_id = self._config.get("base_id", "")
        self._table_id = self._config.get("table_id", "")
        self._view_id = self._config.get("view_id", "")
        self._filter_formula = self._config.get("filter_formula", "")
        self._field_mapping = dict(self._config.get("field_mapping", {}))
        self._output_dir = self._config.get(
            "output_dir", os.path.join(os.getcwd(), "output")
        )

        # 2. 环境变量兜底
        if not self._app_id:
            self._app_id = os.getenv("FEISHU_APP_ID", "")
        if not self._app_secret:
            self._app_secret = os.getenv("FEISHU_APP_SECRET", "")
        if not self._base_id:
            self._base_id = os.getenv("FEISHU_BASE_ID", "")
        if not self._table_id:
            self._table_id = os.getenv("FEISHU_TABLE_ID", "")
        if not self._view_id:
            self._view_id = os.getenv("FEISHU_VIEW_ID", "")

        # 3. 配置文件兜底
        config_paths = [
            os.path.join(os.path.expanduser("~"), ".feishu_config.json"),
            os.path.join(os.getcwd(), ".feishu_config.json"),
        ]
        for cfg_path in config_paths:
            if os.path.isfile(cfg_path):
                try:
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        file_cfg = json.load(f)
                    if not self._app_id:
                        self._app_id = file_cfg.get("app_id", "")
                    if not self._app_secret:
                        self._app_secret = file_cfg.get("app_secret", "")
                    if not self._base_id:
                        self._base_id = file_cfg.get("base_id", "")
                    if not self._table_id:
                        self._table_id = file_cfg.get("table_id", "")
                    logger.debug("已从 %s 加载飞书配置", cfg_path)
                except (json.JSONDecodeError, IOError) as e:
                    logger.warning("读取飞书配置文件 %s 失败: %s", cfg_path, e)

        # 合并用户自定义 field_mapping（优先级高于默认）
        merged = dict(DEFAULT_FIELD_MAPPING)
        merged.update(self._field_mapping)
        self._field_mapping = merged

    # ── Token 管理 ────────────────────────────────────────

    def _get_token(self) -> str:
        """获取/刷新飞书 tenant_access_token（带缓存）"""
        now = time.time()
        if self._token and now < self._token_expires_at - 60:
            return self._token

        if not self._app_id or not self._app_secret:
            raise ValueError(
                "飞书凭据未配置。请设置环境变量 FEISHU_APP_ID / FEISHU_APP_SECRET，"
                "或创建 ~/.feishu_config.json 文件"
            )

        body = json.dumps({
            "app_id": self._app_id,
            "app_secret": self._app_secret,
        }).encode("utf-8")

        req = Request(FEISHU_AUTH_URL, data=body,
                      headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except HTTPError as e:
            raise RuntimeError(f"飞书认证失败 - HTTP {e.code}: {e.reason}")
        except URLError as e:
            raise RuntimeError(f"飞书认证失败 - 网络错误: {e.reason}")

        code = data.get("code", -1)
        if code != 0:
            raise RuntimeError(
                f"飞书认证失败 - code={code}, msg={data.get('msg', 'unknown')}"
            )

        self._token = data["tenant_access_token"]
        self._token_expires_at = now + data.get("expire", FEISHU_TOKEN_TTL)
        logger.debug("飞书 Token 已刷新，有效期至 %s",
                     time.strftime("%H:%M:%S", time.localtime(self._token_expires_at)))
        return self._token

    # ── 数据拉取 ──────────────────────────────────────────

    def _fetch_all_records(self) -> List[dict]:
        """分页拉取飞书表格全部记录

        Returns:
            record 列表，每条为飞书 items 数组中的原始记录
        """
        all_items = []
        page_token: Optional[str] = None
        page = 0
        max_pages = 200  # 安全上限: 200页 × 500条 = 100,000条

        # 构建请求参数
        params = f"page_size={FEISHU_PAGE_SIZE}"
        if self._view_id:
            params += f"&view_id={self._view_id}"
        if self._filter_formula:
            from urllib.parse import quote
            params += f"&filter={quote(self._filter_formula)}"

        headers = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }

        while page < max_pages:
            url = FEISHU_BITABLE_URL.format(
                base_id=self._base_id, table_id=self._table_id
            ) + f"?{params}"
            if page_token:
                url += f"&page_token={page_token}"

            try:
                req = Request(url, headers=headers)
                with urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8")[:300]
                except Exception:
                    pass
                raise RuntimeError(
                    f"飞书 API 请求失败 - HTTP {e.code}: {e.reason}\n"
                    f"  URL: {url[:120]}...\n  Response: {body}"
                )
            except URLError as e:
                raise RuntimeError(f"飞书 API 网络错误: {e.reason}")

            code = data.get("code", -1)
            if code != 0:
                raise RuntimeError(
                    f"飞书 API 返回错误 - code={code}, msg={data.get('msg', 'unknown')}"
                )

            items = data.get("data", {}).get("items", [])
            all_items.extend(items)
            page += 1

            has_more = data.get("data", {}).get("has_more", False)
            if not has_more:
                break
            page_token = data.get("data", {}).get("page_token", "")

        return all_items

    # ── 数据转换 ──────────────────────────────────────────

    def _flatten_records(self, records: List[dict]) -> List[dict]:
        """将飞书 record 展平为简单 dict 列表

        飞书 record 格式:
          { "fields": { "列名1": value1, ... }, "id": "recXXXX" }

        展平后:
          { "列名1": value1, ..., "_record_id": "recXXXX" }
        """
        rows = []
        for record in records:
            row = {}
            fields = record.get("fields", {})
            for col_name, col_value in fields.items():
                # 飞书某些字段可能是列表/对象，序列化为字符串
                if isinstance(col_value, (list, dict)):
                    row[col_name] = json.dumps(col_value, ensure_ascii=False)
                elif col_value is None:
                    row[col_name] = ""
                else:
                    row[col_name] = str(col_value).strip()
            row["_record_id"] = record.get("id", "")
            rows.append(row)
        return rows

    def _apply_field_mapping(self, row: dict) -> dict:
        """将飞书列名映射为标准字段名

        对每一列名尝试:
          1. 精确匹配 field_mapping
          2. 小写模糊匹配 (含关键词即命中)
          3. 保留原列名（以 _original_ 前缀放入）
        """
        mapped = {}
        unmapped = {}

        for col_name, value in row.items():
            if col_name.startswith("_"):
                continue  # 跳过内部字段

            # 精确匹配
            std_name = self._field_mapping.get(col_name)
            if std_name is None:
                # 模糊匹配: 检查 col_name 是否包含某个映射 key
                col_lower = col_name.lower()
                for map_key, map_std in self._field_mapping.items():
                    if map_key.lower() in col_lower or col_lower in map_key.lower():
                        std_name = map_std
                        break

            if std_name:
                # 多个飞书列映射到同一个标准字段时，优先保留非空值
                existing = mapped.get(std_name, "")
                if not existing and value:
                    mapped[std_name] = value
                elif value and existing:
                    # 内容列: 拼接（适用于多个内容字段）
                    if std_name == "review_body":
                        mapped[std_name] = existing + "\n---\n" + value
                    # 其他列: 保留已有值不动
            else:
                unmapped[col_name] = value

        # 未映射的列保留为原始数据
        if unmapped:
            mapped["_original_fields"] = json.dumps(unmapped, ensure_ascii=False)

        return mapped

    def _save_csv(self, rows: List[dict], identifier: str,
                  requested_fields: List[str]) -> str:
        """映射字段并保存为标准 CSV

        Args:
            rows: 展平后的行列表
            identifier: 文件命名标识（ASIN 或 export 名）
            requested_fields: 用户请求的标准字段列表

        Returns:
            输出 CSV 的绝对路径
        """
        # 应用字段映射
        mapped_rows = [self._apply_field_mapping(row) for row in rows]

        # 确定输出字段顺序
        standard_order = [
            "review_id", "asin", "review_body", "rating", "review_date",
            "review_title", "reviewer_name", "verified_purchase",
            "helpful_count", "variant", "reviewer_id",
        ]
        if requested_fields:
            # 按用户请求的顺序
            output_cols = [f for f in requested_fields if f in standard_order]
        else:
            output_cols = list(standard_order)

        # 只保留实际存在的列
        available_cols = set()
        for row in mapped_rows:
            available_cols.update(row.keys())
        output_cols = [c for c in output_cols if c in available_cols]

        # 添加原始字段（如果有）
        if any("_original_fields" in r for r in mapped_rows):
            output_cols.append("_original_fields")

        df = pd.DataFrame(mapped_rows, columns=output_cols)

        # 确保输出目录存在
        os.makedirs(self._output_dir, exist_ok=True)

        safe_id = identifier.replace("/", "_").replace("\\", "_")
        output_path = os.path.join(
            self._output_dir,
            f"feishu_export_{safe_id}.csv"
        )
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

        # 打印字段映射摘要
        mapped_count = sum(
            1 for c in output_cols
            if c not in ("_original_fields", "_record_id")
        )
        print(f"   📋 字段映射: {mapped_count} 个标准字段, "
              f"{len(rows[0]) - mapped_count} 个原始字段保留")

        return os.path.abspath(output_path)


# ── 便捷函数: 从飞书拉取并直接返回 reviews list ──

def fetch_reviews_from_feishu(
    base_id: str = "",
    table_id: str = "",
    asin: str = "",
    app_id: str = "",
    app_secret: str = "",
    output_dir: str = "",
) -> List[dict]:
    """从飞书拉取评论数据并返回 reviews 列表（兼容 data_loader 接口）

    这是一个便捷封装，用于快速集成到 main.py 的 Phase 0 数据加载流程。

    Args:
        base_id: 飞书 Base ID
        table_id: 飞书 Table ID
        asin: 按 ASIN 筛选（为空则拉取全表）
        app_id: 飞书 App ID
        app_secret: 飞书 App Secret
        output_dir: CSV 输出目录

    Returns:
        review dict 列表，格式与 load_reviews_from_file() 兼容
    """
    config = {}
    if app_id:
        config["app_id"] = app_id
    if app_secret:
        config["app_secret"] = app_secret
    if base_id:
        config["base_id"] = base_id
    if table_id:
        config["table_id"] = table_id
    if output_dir:
        config["output_dir"] = output_dir

    fetcher = FeishuFetcher(config)

    # 验证配置
    if not fetcher.validate_config():
        raise ValueError(
            "飞书配置不完整。请确保已设置:\n"
            "  1. FEISHU_APP_ID / FEISHU_APP_SECRET 环境变量\n"
            "  2. FEISHU_BASE_ID / FEISHU_TABLE_ID 环境变量\n"
            "  或创建 ~/.feishu_config.json 文件"
        )

    # 拉取并保存为 CSV
    csv_path = fetcher.fetch(asin=asin)
    print(f"📥 飞书数据已导出: {csv_path}")

    # 读回为 reviews list（兼容现有 data_loader 格式）
    from src.data_loader import load_reviews_from_file
    reviews, _ = load_reviews_from_file(csv_path)
    return reviews
