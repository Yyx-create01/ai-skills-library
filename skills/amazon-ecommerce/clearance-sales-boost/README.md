# 亚马逊清库存与动销分析

本项目读取日本站和美国站的产品信息、库存库龄、补货建议及订单利润表，生成各 SKU 的清货/动销建议和三店铺汇总 HTML 报告。

## 支持的店铺

- haisstronica-JP
- haisstronica-US
- Screwish-US

## 安装

```powershell
python -m pip install -r requirements.txt
```

## 使用

先检查系统自动选择了哪些输入文件：

```powershell
python main.py --check
```

生成三店铺汇总报告：

```powershell
python main.py
```

只生成单个市场报告：

```powershell
python main.py --report jp
python main.py --report us
```

指定分析日期和清货截止日期：

```powershell
python main.py --as-of 2026-08-06 --deadline 2026-09-30
```

默认截止日期为分析日期所在季度的最后一天。美国站目标月销、仓储费和预测利润会按照实际剩余天数动态计算。

报告默认写入 `reports/`，不会自动打开浏览器。需要生成后打开时使用：

```powershell
python main.py --open
```

## 数据目录

```text
data/
├─ 日本/
│  ├─ *产品信息*.xlsx
│  ├─ *库龄*.csv
│  ├─ *补货建议*.xlsx
│  └─ 订单利润/利润统计 Excel
└─ 美国/
   ├─ 产品信息表.xlsx
   ├─ haisstronica*库龄*.csv
   ├─ screwish*库龄*.csv
   ├─ *补货建议*.xlsx
   └─ 订单利润-ASIN-*.xlsx
```

配置文件中的指定文件存在时优先使用；文件被更新或改名后，程序会按匹配规则选择日期/修改时间最新的文件。

## 主要入口

- `main.py`：统一命令行入口
- `final_report.py`：日本站止损清货报告
- `us_report.py`：美国站动销报告
- `merge_all.py`：合并日本站和两个美国店铺报告
- `marketplace.py`：日美站费率和店铺配置
- `runtime.py`：数据发现、分析周期和输出行为

旧版分析脚本仍保留，用于复查历史结果；新运行流程统一从 `main.py` 进入。
