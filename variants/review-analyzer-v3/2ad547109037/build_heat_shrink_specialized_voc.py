"""Build evidence-scoped VOC reports for the heat-shrink connector product line.

The formal analysis unit is parent ASIN + category, because one parent can span
multiple connector forms that require different copy templates. Review counts are
sample evidence counts, never product-level prevalence or defect rates.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


THEMES = {
    "crimp_retention": {
        "label": "压接保持与拉脱",
        "patterns": [r"crimp", r"pull(?:ed|s)? out", r"won.t hold", r"loose", r"slip(?:ped|s)? out", r"barrel", r"collar", r"poor connection"],
        "behavior": "压接后轻拉、安装或受振动时，导线从端子中滑出或连接不稳定",
        "root": "线规与压接筒不匹配 -> 压模/放置位置或剥线长度不合适 -> 金属筒变形不足或开裂 -> 拉脱与返工",
        "response": "明确线规、压接区域和推荐工具类型；用步骤图说明剥线、压接和轻拉检查，不使用“任何工具都适用”表述",
        "value": "在汽车、船舶和维修现场完成连接后即可检查，减少装回设备后才发现断路的返工",
    },
    "seal_waterproof": {
        "label": "热缩密封与防潮结果",
        "patterns": [r"waterproof", r"watertight", r"seal", r"sealed", r"adhesive", r"glue", r"moisture", r"water", r"shrink.*short", r"not.*shrink"],
        "behavior": "加热后胶未均匀溢出、套管收缩不足或长度不够，用户需要追加热缩管或放弃湿区使用",
        "root": "套管/胶层规格或加热窗口不清 -> 加热不均、温度或距离不合适 -> 端部未包覆导线绝缘层 -> 密封预期落空",
        "response": "展示可验证的收缩前后状态、胶环观察点和加热方法；没有测试时把“waterproof”降级为结构说明和使用边界",
        "value": "帮助用户在船舶、拖车和户外维修中判断连接是否真正完成密封，而不是只看套管变小",
    },
    "size_fit": {
        "label": "线规、端子尺寸与接口匹配",
        "patterns": [r"awg", r"gauge", r"size", r"too small", r"too big", r"too large", r"doesn.t fit", r"fit", r"stud", r"#8", r"#10", r"1/4", r"5/16", r"3/8", r"male", r"female"],
        "behavior": "用户按颜色或宽泛线规选择后，发现导线、螺柱、插片宽度或公母结构无法匹配",
        "root": "标题只写宽泛范围 -> 缺少接口尺寸和子体差异 -> 用户依赖颜色或图片猜测 -> 买错、压不牢或无法装配",
        "response": "把线规、螺柱/插片尺寸、颜色、性别和数量拆成子体事实表；Title只保留必要选择信息，规格图给完整矩阵",
        "value": "用户在下单前完成接口核对，降低到工位后才发现尺寸不合的中断",
    },
    "heat_process": {
        "label": "加热工艺与材料损伤",
        "patterns": [r"heat gun", r"torch", r"melt", r"burn", r"overheat", r"temperature", r"flame", r"heat(?:ed|ing)? too", r"shrink(?:s|ing)? (?:too|uneven|well|proper)"],
        "behavior": "用户加热时出现套管烧焦、端子先受损、胶未融化或局部收缩不完全",
        "root": "缺少工具、温度、距离和移动方式说明 -> 用户用明火或停留过久/过短 -> 热量分布失衡 -> 烧损或密封不足",
        "response": "用连续动作图说明热风枪均匀环绕加热、停止条件和冷却检查；未经测试不写具体温度窗口",
        "value": "第一次使用热缩端子的用户更容易得到一致结果，减少因过热报废连接件",
    },
    "material_structure": {
        "label": "金属厚度、筒体结构与耐用性",
        "patterns": [r"thin", r"flimsy", r"metal", r"copper", r"tinned", r"brazed", r"split", r"break", r"broke", r"bend", r"durab"],
        "behavior": "压接或插拔时金属筒开口、变形、断裂，用户怀疑导电截面和长期可靠性",
        "root": "材料/厚度/接缝结构未被验证或表达不清 -> 用户按高负载或重复使用预期操作 -> 端子变形或信任下降",
        "response": "只有规格书、截面测量或测试支持后才写铜材、镀锡、厚度和接缝；图片优先展示可核验结构",
        "value": "让需要长期维修或振动环境连接的用户能够基于结构事实选择，而不是依赖“heavy duty”等主观词",
    },
    "assortment_count": {
        "label": "装箱完整性与规格配比",
        "patterns": [r"missing", r"short", r"count", r"quantity", r"assort", r"selection", r"variety", r"sizes", r"too many", r"not enough", r"pieces"],
        "behavior": "打开包装后发现缺规格、数量不符、常用规格不足或大量低频规格占位",
        "root": "装箱表不清或包装复核不足 -> 用户按总件数而非任务结构购买 -> 到使用时缺关键件或需要再次采购",
        "response": "每个子体发布精确BOM和数量表；评论只能证明“配比/缺数值得核查”，不能直接推导新配比",
        "value": "用户能按项目和库存目的选择混装盒或单规格补充装，减少临时缺件",
    },
    "storage_case": {
        "label": "收纳、识别与取用",
        "patterns": [r"box", r"case", r"organ", r"compartment", r"divider", r"lid", r"latch", r"mixed up", r"spilled", r"storage"],
        "behavior": "携带、翻转或开盒后规格混在一起，用户需要重新分拣，或收纳盒本身损坏",
        "root": "隔板/盒盖/锁扣约束不足 -> 运输振动或翻转 -> 小件跨格混装 -> 识别和补货成本上升",
        "response": "只对盒装产品强调分格、标签和取用逻辑；若无翻转测试，不写防混格或耐摔结论",
        "value": "工作台和移动维修场景下能更快找到正确端子，降低拿错规格的概率",
    },
    "description_mismatch": {
        "label": "图片、标题与实物预期偏差",
        "patterns": [r"advertis", r"description", r"picture", r"photo", r"not as", r"different", r"misleading", r"claim", r"expected"],
        "behavior": "用户收到后发现数量、端子类型、尺寸或材料与图片/标题理解不一致",
        "root": "长标题堆叠多种结构和场景 -> 变体差异未显式展示 -> 用户把父体信息理解成当前子体事实 -> 预期落差",
        "response": "父体统一结构、子体逐项替换事实；主图和规格图只展示当前子体，不混入其他变体",
        "value": "用户在搜索页和详情页都能确认当前选择，减少因变体误读产生的退货和差评",
    },
    "electrical_result": {
        "label": "导通、发热与长期连接结果",
        "patterns": [r"conduct", r"connection", r"contact", r"current", r"amp", r"resistance", r"spark", r"overheat", r"electrical", r"worked", r"works"],
        "behavior": "连接完成后出现间歇导通、发热、火花或用户不敢用于较高负载",
        "root": "端子截面、压接质量和负载边界未说明 -> 用户把线规等同于电流能力 -> 连接成为瓶颈或产生安全担忧",
        "response": "不从线规推导额定电流；只有测试或规格书支持后才写电气性能，并在B5说明遵循设备和导线限制",
        "value": "让用户把端子选择和真实电气边界联系起来，避免把宽泛营销词当作负载承诺",
    },
    "disconnect_cycle": {
        "label": "插拔、拆装与可维护性",
        "patterns": [r"disconnect", r"plug", r"unplug", r"remove", r"replace", r"reconnect", r"male", r"female", r"bullet", r"spade", r"piggyback"],
        "behavior": "用户希望维修时无需剪线，但插拔过程中套管、金属片或导线连接被拉坏",
        "root": "接口尺寸或插拔方法不清 -> 用户拉导线/套管而非端子本体 -> 重复应力传到压接区 -> 松脱或破损",
        "response": "对铲型、子弹头和肩背式说明兼容尺寸、抓持位置和使用边界；无寿命测试不写重复插拔次数",
        "value": "适合需要安装、测试和更换部件的场景，同时降低维护过程破坏连接的风险",
    },
}


POSITIVE_OUTCOMES = {
    "secure_connection": ("压接后保持稳定", [r"strong crimp", r"secure crimp", r"held (?:well|tight)", r"doesn.t pull out", r"solid connection"]),
    "successful_seal": ("热缩后形成可见包覆", [r"sealed (?:well|great)", r"good seal", r"glue.*(?:came|oozed|melted)", r"shrunk.*tight", r"watertight"]),
    "easy_process": ("压接和加热过程容易完成", [r"easy to use", r"worked well", r"works great", r"simple to use", r"easy to crimp", r"easy to shrink"]),
    "correct_fit": ("规格与接口匹配", [r"fit perfectly", r"fit well", r"correct size", r"sized correctly", r"right size"]),
    "useful_assortment": ("混装规格覆盖日常任务", [r"good selection", r"nice selection", r"great assortment", r"variety of sizes", r"had.*size.*needed"]),
    "organized_access": ("分格收纳便于识别和取用", [r"well organized", r"organized case", r"nice case", r"handy case", r"sturdy case", r"easy to find"]),
    "serviceable_disconnect": ("连接可拆装并支持维护", [r"easy to disconnect", r"quick disconnect", r"plug and play", r"remove and replace"]),
}


SCENES = {
    "marine": ("船舶/海洋环境", [r"marine", r"boat", r"watercraft", r"saltwater", r"dock"]),
    "automotive": ("汽车/卡车维修", [r"automotive", r"car", r"truck", r"vehicle", r"stereo", r"headlight"]),
    "trailer_rv": ("拖车/RV布线", [r"trailer", r"rv", r"camper"]),
    "motorcycle_atv": ("摩托车/ATV", [r"motorcycle", r"atv", r"utv", r"dirt bike"]),
    "outdoor": ("户外/潮湿环境", [r"outdoor", r"weather", r"rain", r"moisture", r"underground"]),
    "home_shop": ("家庭维修/工作台库存", [r"home", r"garage", r"shop", r"workbench", r"diy", r"project"]),
    "electronics": ("电子设备/音响", [r"electronics", r"speaker", r"audio", r"radio", r"rc car"]),
    "solar_battery": ("太阳能/电池系统", [r"solar", r"battery", r"inverter"]),
}


FAMILY_META = {
    "ring": {
        "name": "圆形热缩端子",
        "task": "把导线可靠固定到螺柱、接线柱或电池端点，并在压接后完成绝缘与防潮处理",
        "moments": "安装电池、接地线、配电块或设备端子时；用户已经知道线规，但还必须核对螺柱孔径",
        "constraints": "线规、孔径、端子厚度、压接工具与加热方法必须同时匹配",
        "result": "端子能平整落在螺柱上，压接后轻拉不脱，热缩端部形成可检查的包覆",
        "decision_facts": ["件数", "AWG范围", "颜色", "孔径/#号", "金属厚度", "压接筒结构", "热缩与胶层规格"],
        "priority": ["size_fit", "crimp_retention", "seal_waterproof", "material_structure", "heat_process", "electrical_result"],
    },
    "fork": {
        "name": "叉型热缩端子",
        "task": "在不完全拆下螺钉的情况下，把导线接入螺钉端子并保持维修便利",
        "moments": "控制板、接线排和设备螺钉端子布线时，需要快速安装或后续拆换",
        "constraints": "叉口#8/#10、线规、螺钉空间、压接和热缩步骤必须匹配",
        "result": "叉口能进入螺钉下方，紧固后不滑出，导线端保持绝缘和防潮边界",
        "decision_facts": ["件数", "AWG范围", "颜色", "#8/#10叉口", "叉口宽度", "热缩结构"],
        "priority": ["size_fit", "crimp_retention", "seal_waterproof", "heat_process", "material_structure"],
    },
    "spade": {
        "name": "铲型快速插拔端子",
        "task": "建立可拆卸的公母连接，让部件测试、更换或维修时不必剪线重接",
        "moments": "汽车电器、音响、船舶设备或可维护部件安装时，需要后续快速断开",
        "constraints": "公母结构、插片宽度/厚度、线规、压接保持力和正确插拔方式必须匹配",
        "result": "连接可插合、可拆卸，压接区不因插拔受力而松脱，热缩区边界清楚",
        "decision_facts": ["件数", "AWG范围", "颜色", "公/母组成", "插片宽度", "插片厚度", "热缩结构"],
        "priority": ["size_fit", "disconnect_cycle", "crimp_retention", "seal_waterproof", "material_structure", "description_mismatch"],
    },
    "bullet": {
        "name": "子弹头快速插拔端子",
        "task": "建立紧凑的直列公母连接，用于需要拆装的线束或设备连接",
        "moments": "空间有限、线束需要分段安装或后期维护时",
        "constraints": "公母直径、线规、插入力、压接区和套管加热方式必须匹配",
        "result": "公母端稳定插合，维护时可分离，连接区不因拉扯或加热损伤",
        "decision_facts": ["件数", "AWG范围", "颜色", "公/母数量", "子弹头直径", "热缩结构"],
        "priority": ["size_fit", "disconnect_cycle", "crimp_retention", "seal_waterproof", "heat_process"],
    },
    "piggyback": {
        "name": "肩背式/Piggyback端子",
        "task": "在现有插片连接上增加分支或保留额外插接位置",
        "moments": "需要从原有电路引出第二路连接，但不希望剪断或永久改动线束时",
        "constraints": "公母几何、插片尺寸、分支负载、线规和绝缘空间必须明确",
        "result": "主连接与分支都能正确插合，用户清楚它不是通用分线器，也不自动提高负载能力",
        "decision_facts": ["件数", "AWG范围", "颜色", "公母几何", "插片宽度/厚度", "分支使用边界"],
        "priority": ["size_fit", "disconnect_cycle", "crimp_retention", "description_mismatch", "electrical_result"],
    },
    "butt": {
        "name": "热缩对接端子",
        "task": "把两段同规格导线直线拼接，并在压接后恢复绝缘和环境防护",
        "moments": "修复断线、延长线束或替换受损区段时",
        "constraints": "两端线规、剥线长度、压接位置、热缩和胶层完成状态必须匹配",
        "result": "两端导线保持在中心筒内，轻拉不脱，套管两端形成连续包覆",
        "decision_facts": ["件数", "AWG范围", "颜色", "金属筒长度", "热缩倍率", "胶层/密封边界"],
        "priority": ["crimp_retention", "seal_waterproof", "heat_process", "size_fit", "material_structure", "electrical_result"],
    },
    "mixed": {
        "name": "混装热缩端子套装",
        "task": "为多种维修任务预备常用端子，在现场快速识别并取用正确类型和规格",
        "moments": "工作台备货、移动维修、汽车/船舶综合布线或不确定下一次会用哪种端子时",
        "constraints": "端子类型、线规、接口尺寸、数量配比、盒内识别和补货逻辑必须清楚",
        "result": "用户能按任务选择正确端子并完成压接/热缩，不因缺件、拿错或混格中断工作",
        "decision_facts": ["总件数", "端子类型", "AWG范围", "各规格数量", "颜色", "收纳结构", "补货方式"],
        "priority": ["assortment_count", "storage_case", "size_fit", "crimp_retention", "seal_waterproof", "description_mismatch"],
    },
    "non_insulated": {
        "name": "裸端子套装",
        "task": "完成金属压接连接，并由用户另行选择绝缘或热缩方案",
        "moments": "用户需要自行控制绝缘材料、端子结构或后续封装时",
        "constraints": "该产品不是热缩密封端子；材料、尺寸、压接和后续绝缘步骤必须单独确认",
        "result": "用户不会把裸端子误认为防水热缩端子，并能选择匹配的后续绝缘方法",
        "decision_facts": ["总件数", "端子类型", "AWG范围", "接口尺寸", "材料/厚度", "不含绝缘的边界"],
        "priority": ["size_fit", "crimp_retention", "material_structure", "electrical_result", "description_mismatch"],
    },
}


CATEGORY_TO_SHEET = {
    "瓶装叉型热缩": "叉型热缩",
    "瓶装圆形热缩": "瓶装圆形热缩",
    "瓶装肩背式": "瓶装铲型热缩",
    "瓶装铲型热缩": "瓶装铲型热缩",
    "盒装叉型热缩": "叉型热缩",
    "盒装圆形热缩": "盒装圆形热缩",
    "盒装圆形热缩-蓝黄": "盒装圆形热缩",
    "盒装子弹头": "盒装子弹头热缩",
    "盒装子弹头-蓝黄": "盒装子弹头热缩",
    "盒装混装热缩": "盒装混装热缩",
    "盒装混装热缩-蓝黄": "热缩混装-蓝黄盒子",
    "盒装肩背式": "盒装铲型热缩",
    "盒装裸端子": None,
    "盒装铲型热缩": "盒装铲型热缩",
    "盒装铲型热缩-蓝黄": "盒装铲型热缩",
    "袋装BHT": "袋装热缩",
    "袋装叉型热缩": "袋装热缩",
    "袋装圆形热缩": "袋装热缩",
    "袋装子弹头": "袋装热缩",
    "袋装铲型热缩": "袋装热缩",
}


RISK_CLAIMS = {
    "waterproof": (r"\bwaterproof\b|\bwatertight\b", "需要密封/IP或等效测试，评论使用案例不能单独证明"),
    "marine_grade": (r"marine grade", "需要材料、盐雾/腐蚀或适用环境依据"),
    "copper_material": (r"99\.9%|tinned red copper|pure copper|tinned copper", "需要材料规格书或检测报告"),
    "shrink_ratio": (r"\b3\s*:\s*1\b|1/3 heat shrink", "需要套管供应商规格或实测"),
    "brazed_seam": (r"brazed[- ]seam|brazed seam", "需要结构图、截面照片或工艺规格"),
    "flame_retardant": (r"flame[- ]retardant", "需要明确测试标准和报告"),
    "all_standards": (r"all electrical standards|compliant with all", "必须改成具体标准和认证，否则删除"),
    "underground": (r"underground", "需要地下/埋地使用评级"),
    "corrosion": (r"corrosion resistant|salt[- ]resistance|anti oxidation", "需要材料/镀层和腐蚀测试"),
    "metal_thickness": (r"\b(?:0\.7|0\.8|1)\s*mm\b", "需要尺寸规格或抽检记录"),
    "adhesive_lined": (r"adhesive lined|hot melt adhesive|glue", "需要套管结构规格或可视化验证"),
}


@dataclass
class Review:
    sheet: str
    asin: str
    product_name: str
    source: str
    rating: int
    title: str
    body: str
    review_id: str
    helpful: int
    date: str
    themes: tuple[str, ...]
    scenes: tuple[str, ...]


def rich_text(value) -> str:
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict) and item.get("text"):
                parts.append(str(item["text"]))
            elif item:
                parts.append(str(item))
        return ", ".join(parts)
    return "" if value is None else str(value)


def as_int(value, default=0) -> int:
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip())


def match_keys(text: str, definitions: dict) -> tuple[str, ...]:
    lower = text.lower()
    found = []
    for key, value in definitions.items():
        patterns = value["patterns"] if isinstance(value, dict) else value[1]
        if any(re.search(pattern, lower, re.I) for pattern in patterns):
            found.append(key)
    return tuple(found)


def load_reviews(path: Path) -> list[Review]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    reviews = []
    for ws in workbook.worksheets:
        rows = ws.iter_rows(values_only=True)
        header = [str(item or "").strip() for item in next(rows, [])]
        index = {name: pos for pos, name in enumerate(header)}

        def value(row, column):
            pos = index.get(column)
            if pos is None or pos >= len(row):
                return ""
            return normalize_text(str(row[pos] or ""))

        for row in rows:
            asin = value(row, "ASIN")
            body = value(row, "评论正文")
            if not asin or not body:
                continue
            board = value(row, "数据板块")
            brand = value(row, "品牌").lower()
            source = "own" if "现有产品" in board or brand == "haisstronica" else "competitor"
            text = f"{value(row, '评论标题')} {body}"
            reviews.append(Review(
                sheet=ws.title,
                asin=asin,
                product_name=value(row, "品名"),
                source=source,
                rating=as_int(value(row, "星级数值")),
                title=value(row, "评论标题"),
                body=body,
                review_id=value(row, "亚马逊评论ID") or value(row, "ID"),
                helpful=as_int(value(row, "Helpful数")),
                date=value(row, "评论日期"),
                themes=match_keys(text, THEMES),
                scenes=match_keys(text, SCENES),
            ))
    return reviews


def load_tasks(path: Path) -> list[dict]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    ws = workbook["ASIN匹配明细"]
    rows = ws.iter_rows(values_only=True)
    header = [str(item or "") for item in next(rows, [])]
    index = {name: pos for pos, name in enumerate(header)}
    tasks = []
    for row in rows:
        if row[index["listing标签/产品线"]] != "热缩接线端子":
            continue
        tasks.append({name: row[index[name]] for name in [
            "父ASIN", "ASIN", "SKU", "店铺", "品名", "listing标签/产品线", "品类", "品牌",
            "飞书record_id", "飞书标题", "飞书标题字符数", "飞书五点完整度",
        ]})
    return tasks


def load_feishu(path: Path) -> dict[str, dict]:
    records = json.loads(path.read_text(encoding="utf-8"))
    result = {}
    for record in records:
        fields = record.get("fields", {})
        asin = str(fields.get("ASIN") or "").strip()
        if asin:
            result[asin] = {"record_id": record.get("record_id") or record.get("id") or "", **fields}
    return result


def family_for_category(category: str) -> str:
    if "裸端子" in category:
        return "non_insulated"
    if "混装" in category:
        return "mixed"
    if "肩背" in category:
        return "piggyback"
    if "圆形" in category:
        return "ring"
    if "叉型" in category:
        return "fork"
    if "铲型" in category:
        return "spade"
    if "子弹头" in category:
        return "bullet"
    if "BHT" in category:
        return "butt"
    return "mixed"


def dedupe_reviews(reviews: Iterable[Review]) -> list[Review]:
    chosen = {}
    for review in reviews:
        key = review.review_id or f"{review.asin}:{review.title}:{review.body}"
        current = chosen.get(key)
        if current is None or (review.helpful, len(review.body)) > (current.helpful, len(current.body)):
            chosen[key] = review
    return list(chosen.values())


def theme_counts(reviews: Iterable[Review], negative_only=False, positive_only=False) -> Counter:
    counts = Counter()
    for review in reviews:
        if negative_only and review.rating > 3:
            continue
        if positive_only and review.rating < 4:
            continue
        counts.update(review.themes)
    return counts


def representative_quotes(reviews: Iterable[Review], theme: str, limit=2, positive=False) -> list[Review]:
    candidates = [
        review for review in reviews
        if theme in review.themes and ((review.rating >= 4) if positive else (review.rating <= 3))
    ]
    candidates.sort(key=lambda item: (item.helpful, len(item.body)), reverse=True)
    return candidates[:limit]


def relevant_snippet(body: str, patterns: list[str], limit=320) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", normalize_text(body))
    matched = [sentence for sentence in sentences if any(re.search(pattern, sentence, re.I) for pattern in patterns)]
    selected = " ".join(matched[:2]) if matched else normalize_text(body)
    return selected[:limit]


def positive_signals(reviews: Iterable[Review]) -> list[dict]:
    results = []
    positive_reviews = [review for review in reviews if review.rating >= 4]
    negative_cues = re.compile(r"\b(?:but|however|problem|issue|poor|missing|wrong|failed|junk|flimsy|thin)\b|doesn.t|didn.t|not\s+(?:fit|work|hold|seal)|too\s+(?:small|big|large|short)", re.I)
    for key, (label, patterns) in POSITIVE_OUTCOMES.items():
        matches = []
        snippets = {}
        for review in positive_reviews:
            sentences = re.split(r"(?<=[.!?])\s+", normalize_text(review.body))
            clean_matches = [
                sentence for sentence in sentences
                if any(re.search(pattern, sentence, re.I) for pattern in patterns)
                and not negative_cues.search(re.sub(r"no issues?", "", sentence, flags=re.I))
            ]
            if clean_matches:
                matches.append(review)
                snippets[review.review_id] = " ".join(clean_matches[:2])[:300]
        matches = dedupe_reviews(matches)
        matches.sort(key=lambda item: (item.helpful, len(item.body)), reverse=True)
        if matches:
            example = matches[0]
            results.append({
                "signal": key,
                "label": label,
                "mentions": len(matches),
                "evidence": [{
                    "review_id": example.review_id,
                    "asin": example.asin,
                    "body": snippets.get(example.review_id) or relevant_snippet(example.body, patterns, 300),
                }],
                "interpretation": "这是样本中的买家可感知结果，可用于任务结果和买家语言；不能替代材料、密封或电气性能测试。",
            })
    return sorted(results, key=lambda item: item["mentions"], reverse=True)[:5]


def claim_audit(children: list[dict], feishu: dict[str, dict]) -> list[dict]:
    findings = []
    for claim, (pattern, proof) in RISK_CLAIMS.items():
        affected = []
        for child in children:
            fields = feishu.get(child["ASIN"], {})
            content = " ".join(str(fields.get(key) or "") for key in ["标题", "五点1", "五点2", "五点3", "五点4", "五点5"])
            if re.search(pattern, content, re.I):
                affected.append(child["ASIN"])
        if affected:
            findings.append({"claim": claim, "affected": affected, "proof": proof})
    return findings


def scene_summary(reviews: Iterable[Review]) -> list[dict]:
    counts = Counter()
    examples = defaultdict(list)
    for review in reviews:
        for scene in review.scenes:
            counts[scene] += 1
            if len(examples[scene]) < 2:
                examples[scene].append(review.review_id)
    return [
        {"scene": SCENES[key][0], "mentions": count, "evidence_refs": examples[key]}
        for key, count in counts.most_common()
    ]


def review_scope_for_group(group: dict, all_reviews: list[Review], parent_asins: set[str]) -> dict:
    child_asins = {item["ASIN"] for item in group["children"]}
    direct_rows = [review for review in all_reviews if review.asin in child_asins]
    direct = dedupe_reviews(direct_rows)
    direct_ids = {item.review_id for item in direct}
    parent_rows = [review for review in all_reviews if review.asin in parent_asins]
    parent_shared = [review for review in dedupe_reviews(parent_rows) if review.review_id not in direct_ids]
    parent_shared_ids = {item.review_id for item in parent_shared}
    sheet = CATEGORY_TO_SHEET.get(group["category"])
    family_rows = [review for review in all_reviews if sheet and review.sheet == sheet]
    family_own = [
        review for review in dedupe_reviews(review for review in family_rows if review.source == "own")
        if review.review_id not in direct_ids and review.review_id not in parent_shared_ids
    ]
    family_comp = dedupe_reviews(review for review in family_rows if review.source == "competitor")
    return {
        "sheet": sheet,
        "direct": direct,
        "parent_shared": parent_shared,
        "family_own": family_own,
        "family_comp": family_comp,
    }


def child_evidence(children: list[dict], reviews: list[Review], review_id_asins: dict[str, set[str]], feishu: dict[str, dict]) -> list[dict]:
    output = []
    for child in children:
        rows = dedupe_reviews(review for review in reviews if review.asin == child["ASIN"])
        exclusive = [review for review in rows if len(review_id_asins.get(review.review_id, set())) == 1]
        shared = [review for review in rows if len(review_id_asins.get(review.review_id, set())) > 1]
        if exclusive:
            status = "子体评论直接支持"
        elif shared:
            status = "父体/变体共享VOC支持"
        else:
            status = "无子体评论；仅飞书事实+父体/形态证据"
        fields = feishu.get(child["ASIN"], {})
        output.append({
            **child,
            "exclusive_reviews": len(exclusive),
            "shared_reviews": len(shared),
            "evidence_status": status,
            "feishu_rating": fields.get("评分", ""),
            "feishu_review_count": fields.get("评论数", ""),
            "feishu_category": rich_text(fields.get("品类")),
        })
    return output


def build_group_analysis(group: dict, scopes: dict, feishu: dict[str, dict], child_status: list[dict]) -> dict:
    family = family_for_category(group["category"])
    meta = FAMILY_META[family]
    direct = scopes["direct"]
    family_own = scopes["family_own"]
    family_comp = scopes["family_comp"]
    parent_shared = scopes["parent_shared"]

    priority = list(meta["priority"])
    allowed_themes = set(priority) | {"description_mismatch"}
    if "盒装" in group["category"] or family == "mixed":
        allowed_themes.update({"assortment_count", "storage_case"})
    if family in {"spade", "bullet", "piggyback"}:
        allowed_themes.add("disconnect_cycle")
    all_theme_keys = [key for key in THEMES if key in allowed_themes]
    evidence_scores = {}
    for key in all_theme_keys:
        evidence_scores[key] = (
            5 * theme_counts(direct, negative_only=True).get(key, 0)
            + (3 if not direct else 0) * theme_counts(parent_shared, negative_only=True).get(key, 0)
            + 2 * theme_counts(family_own, negative_only=True).get(key, 0)
            + theme_counts(family_comp, negative_only=True).get(key, 0)
            + (4 if key in priority else 0)
        )
    ordered_themes = sorted(all_theme_keys, key=lambda key: (evidence_scores[key], -priority.index(key) if key in priority else -99), reverse=True)
    pains = []
    used_quote_ids = set()
    for key in ordered_themes[:6]:
        direct_count = theme_counts(direct, negative_only=True).get(key, 0)
        parent_count = theme_counts(parent_shared, negative_only=True).get(key, 0)
        own_count = theme_counts(family_own, negative_only=True).get(key, 0)
        comp_count = theme_counts(family_comp, negative_only=True).get(key, 0)
        if direct_count + parent_count + own_count + comp_count == 0 and key not in priority:
            continue
        quote_pool = direct or family_own or parent_shared or family_comp
        quotes = [
            quote for quote in representative_quotes(quote_pool, key, limit=6)
            if quote.review_id not in used_quote_ids
        ][:2]
        used_quote_ids.update(quote.review_id for quote in quotes)
        theme = THEMES[key]
        pains.append({
            "theme": key,
            "label": theme["label"],
            "behavior": theme["behavior"],
            "root_chain": theme["root"],
            "product_response": theme["response"],
            "scene_value": theme["value"],
            "direct_negative_mentions": direct_count,
            "parent_shared_negative_mentions": parent_count,
            "family_own_negative_mentions": own_count,
            "competitor_negative_mentions": comp_count,
            "quotes": [{
                "review_id": q.review_id,
                "asin": q.asin,
                "rating": q.rating,
                "body": relevant_snippet(q.body, theme["patterns"], 360),
                "source": q.source,
            } for q in quotes],
        })

    positive_pool = direct or family_own or parent_shared
    positives = positive_signals(positive_pool)

    return {
        "parent_asin": group["parent_asin"],
        "category": group["category"],
        "family": family,
        "family_name": meta["name"],
        "children": child_status,
        "review_scope": {
            "mapped_sheet": scopes["sheet"],
            "direct_unique_reviews": len(direct),
            "direct_review_asins": sorted({review.asin for review in direct}),
            "parent_shared_unique_reviews": len(parent_shared),
            "family_own_unique_reviews": len(family_own),
            "family_competitor_unique_reviews": len(family_comp),
            "interpretation": "以上均为供应评论库中的去重样本证据数，不是商品真实评论总量或问题发生率。",
        },
        "scene_task_model": {
            "person_moment": meta["moments"],
            "task": meta["task"],
            "constraints": meta["constraints"],
            "desired_result": meta["result"],
            "observed_scenes": scene_summary(direct or family_own or family_comp)[:6],
        },
        "pain_root_causes": pains,
        "selling_point_validation": positives,
        "decision_facts": meta["decision_facts"],
        "claim_audit": claim_audit(group["children"], feishu),
        "listing_implications": {
            "title": "统一产品身份和必要选择事实；数量、线规、接口尺寸/性别按子体替换，删除场景堆叠与无证明性能词。",
            "highlights": "只写Title之外且有证据的结构、材料、认证、兼容性或比较维度；不重复数量/AWG/颜色等Title事实。",
            "bullets": [
                "B1 子体准确规格与包装内容",
                "B2 该连接结构的选择与兼容逻辑",
                "B3 压接、加热和结果检查步骤",
                "B4 证据支持的使用场景与任务结果",
                "B5 电气、环境、接口和误用边界",
            ],
        },
    }


def safe_name(value: str) -> str:
    return re.sub(r"[<>:\"/\\|?*]+", "_", value).strip()


def render_markdown(analysis: dict) -> str:
    scope = analysis["review_scope"]
    model = analysis["scene_task_model"]
    lines = [
        f"# {analysis['category']} · {analysis['parent_asin']} 专项VOC",
        "",
        "> 本报告服务老链接文案优化。评论为星级分层/供应样本，所有评论占比只表示样本内信号，不代表真实差评率或市场发生率。",
        "",
        "## 一、证据边界",
        "",
        f"- 对应评论工作表：`{scope['mapped_sheet'] or '无直接同形态工作表'}`",
        f"- 子体直接去重评论：{scope['direct_unique_reviews']} 条，涉及 ASIN：{', '.join(scope['direct_review_asins']) or '无'}",
        f"- 同父体其他形态共享评论：{scope['parent_shared_unique_reviews']} 条",
        f"- 同形态其他本品评论池：{scope['family_own_unique_reviews']} 条",
        f"- 同形态竞品评论池：{scope['family_competitor_unique_reviews']} 条",
        f"- 解释：{scope['interpretation']}",
        "",
        "## 二、人物—时刻—环境—约束",
        "",
        f"- 人物与时刻：{model['person_moment']}",
        f"- 真正任务：{model['task']}",
        f"- 关键约束：{model['constraints']}",
        f"- 期望结果：{model['desired_result']}",
        "",
        "### 评论中识别的场景",
        "",
        "| 场景 | 样本提及 | 证据ID |",
        "|---|---:|---|",
    ]
    for item in model["observed_scenes"]:
        lines.append(f"| {item['scene']} | {item['mentions']} | {', '.join(item['evidence_refs'])} |")
    if not model["observed_scenes"]:
        lines.append("| 暂无足够直接场景文本 | 0 | - |")

    lines.extend(["", "## 三、痛点根因链", ""])
    for index, pain in enumerate(analysis["pain_root_causes"], 1):
        lines.extend([
            f"### {index}. {pain['label']}",
            "",
            f"- 行为问题：{pain['behavior']}",
            f"- 根因链：{pain['root_chain']}",
            f"- 产品/Listing回应：{pain['product_response']}",
            f"- 场景价值：{pain['scene_value']}",
            f"- 证据计数：子体直接 {pain['direct_negative_mentions']} / 父体共享 {pain['parent_shared_negative_mentions']} / 同形态其他本品 {pain['family_own_negative_mentions']} / 竞品 {pain['competitor_negative_mentions']}",
        ])
        for quote in pain["quotes"]:
            lines.append(f"> {quote['review_id']} · {quote['asin']} · ★{quote['rating']} · {quote['body']}")
        lines.append("")

    lines.extend(["## 四、卖点验证", ""])
    if analysis["selling_point_validation"]:
        for item in analysis["selling_point_validation"]:
            lines.append(f"- **{item['label']}**：正向样本提及 {item['mentions']}；{item['interpretation']}")
            for quote in item["evidence"]:
                lines.append(f"  - {quote['review_id']} · {quote['asin']}：{quote['body']}")
    else:
        lines.append("- 当前模板单位没有足够子体正向评论；只能使用父体/同形态语言，不能写成子体已验证性能。")

    lines.extend(["", "## 五、买家必须确认的决策事实", ""])
    for fact in analysis["decision_facts"]:
        lines.append(f"- {fact}")

    lines.extend(["", "## 六、当前Listing声明审计", ""])
    if analysis["claim_audit"]:
        lines.extend(["| 声明类型 | 涉及子体数 | 需要的证明 |", "|---|---:|---|"])
        for item in analysis["claim_audit"]:
            lines.append(f"| `{item['claim']}` | {len(item['affected'])} | {item['proof']} |")
    else:
        lines.append("- 未检测到预设高风险声明；仍需逐项核对规格和认证。")

    lines.extend(["", "## 七、父体模板对Listing的输入", ""])
    lines.append(f"- Title：{analysis['listing_implications']['title']}")
    lines.append(f"- Highlights：{analysis['listing_implications']['highlights']}")
    for bullet in analysis["listing_implications"]["bullets"]:
        lines.append(f"- {bullet}")

    lines.extend(["", "## 八、子体专属证据状态", "", "| ASIN | SKU | 品名 | 飞书评分/评论数 | 独占评论 | 共享评论 | 证据状态 |", "|---|---|---|---|---:|---:|---|"])
    for child in analysis["children"]:
        rating = f"{child['feishu_rating']} / {child['feishu_review_count']}"
        lines.append(f"| {child['ASIN']} | {child['SKU']} | {child['品名']} | {rating} | {child['exclusive_reviews']} | {child['shared_reviews']} | {child['evidence_status']} |")
    return "\n".join(lines) + "\n"


def inline_markdown(value: str) -> str:
    escaped = html.escape(value)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def markdown_body(markdown: str) -> str:
    lines = markdown.splitlines()
    output = []
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if stripped.startswith("|") and index + 1 < len(lines) and re.match(r"^\|?\s*:?-+", lines[index + 1].strip()):
            headers = [item.strip() for item in stripped.strip("|").split("|")]
            index += 2
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append([item.strip() for item in lines[index].strip().strip("|").split("|")])
                index += 1
            output.append("<div class=\"table-wrap\"><table><thead><tr>" + "".join(f"<th>{inline_markdown(item)}</th>" for item in headers) + "</tr></thead><tbody>")
            for row in rows:
                output.append("<tr>" + "".join(f"<td>{inline_markdown(item)}</td>" for item in row) + "</tr>")
            output.append("</tbody></table></div>")
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            output.append(f"<h{level}>{inline_markdown(heading.group(2))}</h{level}>")
            index += 1
            continue
        if stripped.startswith(">"):
            output.append(f"<blockquote>{inline_markdown(stripped[1:].strip())}</blockquote>")
            index += 1
            continue
        if re.match(r"^-\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^\s*-\s+", lines[index]):
                items.append(re.sub(r"^\s*-\s+", "", lines[index]))
                index += 1
            output.append("<ul>" + "".join(f"<li>{inline_markdown(item)}</li>" for item in items) + "</ul>")
            continue
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^\d+\.\s+", lines[index].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[index].strip()))
                index += 1
            output.append("<ol>" + "".join(f"<li>{inline_markdown(item)}</li>" for item in items) + "</ol>")
            continue
        output.append(f"<p>{inline_markdown(stripped)}</p>")
        index += 1
    return "\n".join(output)


def markdown_to_html(markdown: str, title: str) -> str:
    body = markdown_body(markdown)
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>
:root{{--ink:#17212b;--muted:#5f6b76;--line:#d9e0e7;--accent:#155e75;--soft:#eef6f8;--warn:#fff7e6}}
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f8;color:var(--ink);font-family:Arial,'Microsoft YaHei',sans-serif;line-height:1.65}}
main{{max-width:1180px;margin:24px auto;background:white;border:1px solid var(--line);padding:38px 48px}}
h1{{font-size:30px;line-height:1.25;margin:0 0 24px}}h2{{font-size:21px;margin:34px 0 14px;padding-bottom:8px;border-bottom:2px solid var(--accent)}}h3{{font-size:17px;margin:26px 0 10px}}
p{{margin:9px 0}}blockquote{{margin:18px 0;padding:12px 16px;background:var(--warn);border-left:4px solid #c98200;color:#4a3b18}}
ul,ol{{padding-left:24px;margin:10px 0}}li{{margin:5px 0}}code{{background:#eef1f4;padding:2px 5px;border-radius:3px}}a{{color:#0e7490;text-decoration:none}}a:hover{{text-decoration:underline}}
.table-wrap{{overflow-x:auto;margin:12px 0 20px}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border:1px solid var(--line);padding:9px 10px;text-align:left;vertical-align:top}}th{{background:var(--soft);white-space:nowrap}}
@media(max-width:760px){{main{{margin:0;padding:20px;border:0}}h1{{font-size:24px}}h2{{font-size:19px}}table{{font-size:12px}}}}
</style></head><body><main>{body}</main></body></html>"""


def write_excel(path: Path, analyses: list[dict], line_summary: dict):
    workbook = Workbook()
    ws = workbook.active
    ws.title = "产品线总览"
    ws.append(["指标", "值", "说明"])
    for key, value, note in line_summary["metrics"]:
        ws.append([key, value, note])

    ws2 = workbook.create_sheet("父体模板单位")
    ws2.append(["父ASIN", "品类", "子ASIN数", "评论工作表", "直接评论", "父体共享", "同形态本品", "同形态竞品", "首要痛点", "声明风险数", "报告文件"])
    for item in analyses:
        scope = item["review_scope"]
        ws2.append([
            item["parent_asin"], item["category"], len(item["children"]), scope["mapped_sheet"],
            scope["direct_unique_reviews"], scope["parent_shared_unique_reviews"],
            scope["family_own_unique_reviews"], scope["family_competitor_unique_reviews"],
            " / ".join(pain["label"] for pain in item["pain_root_causes"][:3]),
            len(item["claim_audit"]), item["report_html"],
        ])

    ws3 = workbook.create_sheet("子ASIN证据状态")
    ws3.append(["父ASIN", "品类", "ASIN", "SKU", "品名", "飞书评分", "飞书评论数", "独占评论", "共享评论", "证据状态"])
    for item in analyses:
        for child in item["children"]:
            ws3.append([
                item["parent_asin"], item["category"], child["ASIN"], child["SKU"], child["品名"],
                child["feishu_rating"], child["feishu_review_count"], child["exclusive_reviews"],
                child["shared_reviews"], child["evidence_status"],
            ])

    ws4 = workbook.create_sheet("痛点根因")
    ws4.append(["父ASIN", "品类", "痛点", "行为问题", "根因链", "产品回应", "场景价值", "直接", "父体共享", "同形态本品", "竞品", "证据ID"])
    for item in analyses:
        for pain in item["pain_root_causes"]:
            ws4.append([
                item["parent_asin"], item["category"], pain["label"], pain["behavior"], pain["root_chain"],
                pain["product_response"], pain["scene_value"], pain["direct_negative_mentions"],
                pain["parent_shared_negative_mentions"], pain["family_own_negative_mentions"],
                pain["competitor_negative_mentions"], ", ".join(q["review_id"] for q in pain["quotes"]),
            ])

    ws5 = workbook.create_sheet("声明审计")
    ws5.append(["父ASIN", "品类", "声明类型", "涉及子体", "所需证明"])
    for item in analyses:
        for claim in item["claim_audit"]:
            ws5.append([item["parent_asin"], item["category"], claim["claim"], ", ".join(claim["affected"]), claim["proof"]])

    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for column in sheet.columns:
            letter = column[0].column_letter
            max_len = max(len(str(cell.value or "")) for cell in column[:200])
            sheet.column_dimensions[letter].width = min(max(max_len + 2, 12), 48)
            for cell in column:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
    workbook.save(path)


def build_line_summary(analyses: list[dict], reviews: list[Review], tasks: list[dict]) -> dict:
    unique_reviews = dedupe_reviews(reviews)
    own = [review for review in unique_reviews if review.source == "own"]
    competitor = [review for review in unique_reviews if review.source == "competitor"]
    themes = theme_counts(unique_reviews, negative_only=True)
    scenes = scene_summary(unique_reviews)
    child_statuses = Counter(
        child["evidence_status"] for analysis in analyses for child in analysis["children"]
    )
    claim_asins = defaultdict(set)
    for analysis in analyses:
        for claim in analysis["claim_audit"]:
            claim_asins[claim["claim"]].update(claim["affected"])
    template_statuses = Counter()
    for analysis in analyses:
        scope = analysis["review_scope"]
        if scope["direct_unique_reviews"]:
            template_statuses["有子体直接评论"] += 1
        elif scope["parent_shared_unique_reviews"] or scope["family_own_unique_reviews"]:
            template_statuses["仅父体/同形态证据"] += 1
        else:
            template_statuses["仅产品线共性与飞书事实"] += 1
    return {
        "metrics": [
            ("子ASIN", len(tasks), "任务表中热缩接线端子范围"),
            ("唯一父ASIN", len({item['父ASIN'] for item in tasks}), "父ASIN字段去重"),
            ("正式VOC/文案模板单位", len(analyses), "父ASIN+品类；同父体不同结构拆开"),
            ("评论库物理有效行", len(reviews), "未去重；不可当作评论总量"),
            ("去重评论ID", len(unique_reviews), "跨变体共享评论只计一次"),
            ("去重本品评论", len(own), "星级分层样本"),
            ("去重竞品评论", len(competitor), "同形态竞品样本"),
        ],
        "top_pains": [{"theme": THEMES[key]["label"], "mentions": count} for key, count in themes.most_common(8)],
        "top_scenes": scenes[:8],
        "child_evidence_status": dict(child_statuses),
        "template_evidence_status": dict(template_statuses),
        "claim_risk_summary": [
            {"claim": claim, "asins": len(asins), "proof": RISK_CLAIMS[claim][1]}
            for claim, asins in sorted(claim_asins.items(), key=lambda item: len(item[1]), reverse=True)
        ],
    }


def render_line_markdown(summary: dict, analyses: list[dict]) -> str:
    lines = [
        "# 热缩接线端子产品线专项VOC总览",
        "",
        "> 范围：老链接优化。正式模板单位按“父ASIN+品类”划分；评论为星级分层/供应样本，不能用于推导真实差评率。",
        "",
        "## 一、范围与口径",
        "",
        "| 指标 | 值 | 说明 |",
        "|---|---:|---|",
    ]
    for key, value, note in summary["metrics"]:
        lines.append(f"| {key} | {value} | {note} |")
    lines.extend(["", "## 二、产品线共性行为问题", "", "| 痛点 | 去重样本提及 |", "|---|---:|"])
    for item in summary["top_pains"]:
        lines.append(f"| {item['theme']} | {item['mentions']} |")
    lines.extend(["", "这些计数用于确定深挖顺序，不代表市场发生率。产品线共性根因集中在：选择信息不完整、压接与加热过程不透明、密封完成状态难判断、材料/性能声明证据不足，以及混装盒的装箱与识别成本。", "", "## 三、产品线共性场景", "", "| 场景 | 去重样本提及 |", "|---|---:|"])
    for item in summary["top_scenes"]:
        lines.append(f"| {item['scene']} | {item['mentions']} |")
    lines.extend([
        "",
        "## 四、产品线大逻辑",
        "",
        "1. 用户不是在购买“waterproof”等形容词，而是在购买一次能完成的连接任务：选对端子、压牢导线、均匀加热、检查结果、装回设备。",
        "2. 购买障碍首先是买错：线规之外还要确认孔径、叉口、插片宽厚、公母结构和端子类型。Title与规格图必须承担选择责任。",
        "3. 第二障碍是做错：压模、剥线长度、加热方式和停止条件不清。Bullets和图片应把过程写成可观察动作。",
        "4. 第三障碍是无法判断结果：轻拉、胶环、包覆长度和接口插合状态应成为完成标准。",
        "5. 材料、密封、耐腐蚀、阻燃、地下使用和电气性能必须由产品资料或测试证明；评论只能证明用户关心这些结果。",
        "6. 混装盒解决的是不确定任务下的库存覆盖和取用效率；单规格袋/瓶解决的是已知规格的补货效率，两者不能使用同一购买理由。",
        "",
        "## 五、证据覆盖状态",
        "",
        "### 模板单位",
        "",
        "| 状态 | 模板单位数 |",
        "|---|---:|",
    ])
    for status, count in summary["template_evidence_status"].items():
        lines.append(f"| {status} | {count} |")
    lines.extend(["", "### 子ASIN", "", "| 状态 | 子ASIN数 |", "|---|---:|"])
    for status, count in summary["child_evidence_status"].items():
        lines.append(f"| {status} | {count} |")
    lines.extend(["", "## 六、当前Listing高风险声明", "", "| 声明 | 涉及子ASIN | 发布前需要的证明 |", "|---|---:|---|"])
    for item in summary["claim_risk_summary"]:
        lines.append(f"| `{item['claim']}` | {item['asins']} | {item['proof']} |")
    lines.extend([
        "",
        "## 七、专项VOC报告索引",
        "",
        "| 父ASIN | 品类 | 子ASIN | 直接评论 | 证据边界 | 报告 |",
        "|---|---|---:|---:|---|---|",
    ])
    for item in analyses:
        scope = item["review_scope"]
        boundary = "子体直接" if scope["direct_unique_reviews"] else ("同形态/父体共享" if scope["family_own_unique_reviews"] or scope["parent_shared_unique_reviews"] else "仅产品线共性")
        lines.append(f"| {item['parent_asin']} | {item['category']} | {len(item['children'])} | {scope['direct_unique_reviews']} | {boundary} | [打开专项报告]({item['report_html']}) |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-workbook", required=True)
    parser.add_argument("--reviews", required=True)
    parser.add_argument("--feishu", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    task_path = Path(args.task_workbook)
    review_path = Path(args.reviews)
    feishu_path = Path(args.feishu)
    output_dir = Path(args.output_dir)
    report_dir = output_dir / "父体专项VOC"
    report_dir.mkdir(parents=True, exist_ok=True)

    tasks = load_tasks(task_path)
    reviews = load_reviews(review_path)
    feishu = load_feishu(feishu_path)
    review_id_asins = defaultdict(set)
    for review in reviews:
        review_id_asins[review.review_id].add(review.asin)

    grouped = defaultdict(list)
    parent_children = defaultdict(set)
    for task in tasks:
        grouped[(task["父ASIN"], task["品类"])].append(task)
        parent_children[task["父ASIN"]].add(task["ASIN"])

    analyses = []
    for index, ((parent_asin, category), children) in enumerate(sorted(grouped.items(), key=lambda item: (item[0][1], item[0][0])), 1):
        group = {"parent_asin": parent_asin, "category": category, "children": children}
        scopes = review_scope_for_group(group, reviews, parent_children[parent_asin])
        statuses = child_evidence(children, reviews, review_id_asins, feishu)
        analysis = build_group_analysis(group, scopes, feishu, statuses)
        filename = f"{index:02d}_{safe_name(category)}_{parent_asin}_专项VOC.md"
        analysis["report_file"] = f"父体专项VOC/{filename}"
        analysis["report_html"] = f"父体专项VOC/{filename.replace('.md', '.html')}"
        markdown = render_markdown(analysis)
        (report_dir / filename).write_text(markdown, encoding="utf-8")
        (report_dir / filename.replace(".md", ".html")).write_text(
            markdown_to_html(markdown, f"{category} {parent_asin} 专项VOC"), encoding="utf-8"
        )
        analyses.append(analysis)

    summary = build_line_summary(analyses, reviews, tasks)
    line_markdown = render_line_markdown(summary, analyses)
    (output_dir / "热缩接线端子_产品线VOC总览.md").write_text(line_markdown, encoding="utf-8")
    (output_dir / "热缩接线端子_产品线VOC总览.html").write_text(
        markdown_to_html(line_markdown, "热缩接线端子产品线专项VOC总览"), encoding="utf-8"
    )
    (output_dir / "热缩接线端子_专项VOC数据.json").write_text(
        json.dumps({"generated_at": datetime.now().isoformat(timespec="seconds"), "summary": summary, "analyses": analyses}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_excel(output_dir / "热缩接线端子_专项VOC证据总表.xlsx", analyses, summary)

    manifest = {
        "product_line": "热缩接线端子",
        "child_asins": len(tasks),
        "unique_parent_asins": len({task["父ASIN"] for task in tasks}),
        "formal_template_units": len(analyses),
        "reports": [analysis["report_html"] for analysis in analyses],
        "main_report": "热缩接线端子_产品线VOC总览.html",
        "evidence_workbook": "热缩接线端子_专项VOC证据总表.xlsx",
        "structured_data": "热缩接线端子_专项VOC数据.json",
    }
    (output_dir / "deliverable_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
