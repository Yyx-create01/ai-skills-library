from pathlib import Path

import build_heat_shrink_competitor_table as base


base.CATEGORY_LABEL = "绝缘接线端子"
base.OUTPUT_DIR = base.ROOT / "output" / "insulated-terminal-competitor-selling-points-20260724"
base.OUTPUT_XLSX = base.OUTPUT_DIR / "绝缘接线端子竞品_38个ASIN卖点表.xlsx"
base.OUTPUT_CSV = base.OUTPUT_DIR / "绝缘接线端子竞品_38个ASIN卖点表.csv"

base.THEMES = [
    ("尼龙绝缘/安全防护", ["nylon", "insulated", "insulation", "protective sleeve", "shock", "short circuit"]),
    ("黄铜/镀锡铜导电", ["brass", "tinned copper", "tin-plated", "copper", "conductivity", "current flow", "low resistance"]),
    ("强压接/不脱线", ["strong crimp", "secure crimp", "won't slip", "will not slip", "pull strength", "tight connection", "wire retention", "double crimp"]),
    ("公母快速插拔", ["quick disconnect", "male and female", "male/female", "disconnect", "plug and unplug", "mated", "spade connector"]),
    ("半透明套管/可视检查", ["transparent", "translucent", "visual inspection", "see the wire", "visible", "inspection"]),
    ("规格覆盖/颜色识别", ["awg", "gauge", "color-coded", "wire gauge imprint", "easy identification", "different colors", "sizes"]),
    ("耐高温/阻燃", ["high temperature", "heat resistant", "flame retardant", "fire retardant", "temperature range"]),
    ("耐腐蚀/抗氧化", ["corrosion", "anti-corrosion", "oxidation", "rust", "tin plating"]),
    ("快速安装/易压接", ["easy to use", "easy application", "easy to crimp", "strip", "crimp", "seconds", "installation"]),
    ("多规格套装/分类收纳", ["assortment", "storage box", "organized", "compartments", "removable", "divider", "package includes", "pcs"]),
    ("汽车/船舶/家装场景", ["automotive", "car", "marine", "boat", "motorcycle", "home", "stereo", "appliance", "industrial"]),
    ("工具适配/专业压接", ["crimping tool", "crimper", "ratcheting", "pliers", "professional"]),
    ("认证与合规", ["ul listed", "ul certified", "rohs", "sgs", "ce", "iso 9001", "reach"]),
    ("质保/售后", ["warranty", "after-sale", "customer service", "refund", "replacement", "quality assurance"]),
]


def insulated_visual_hypothesis(row, listing_themes, kind):
    category = base.clean(row.get("品类"))
    themes = []
    if "尼龙铲型" in category:
        themes.extend(["尼龙套管结构与绝缘覆盖", "公母铲型插接尺寸", "快速插拔演示"])
    elif "插簧" in category:
        themes.extend(["裸黄铜/镀锡插簧结构", "公母端子匹配与锁止", "护套或压接结构"])
    elif "管型" in category:
        themes.extend(["管型端头压接前后对比", "线芯防散丝与端子排安装", "线径和长度规格"])
    if "盒装" in category:
        themes.append("全套规格配比与分格收纳")
    elif "瓶装" in category:
        themes.append("单规格大数量与瓶装便携")
    else:
        themes.append("单规格袋装数量与快速补货")
    themes.extend(listing_themes[:5])
    if kind == "aplus":
        themes.extend(["材料导电与绝缘层说明", "剥线—压接—插接流程", "汽车/电器/配电场景"])
    else:
        themes.extend(["规格色标图", "压接细节与拉力表现", "实际安装场景"])
    return "；".join(dict.fromkeys(themes))


def insulated_positioning(row, themes):
    category = base.clean(row.get("品类"))
    if "盒装" in category:
        lead = "多规格分类套装"
    elif "瓶装" in category:
        lead = "单规格大数量补充装"
    else:
        lead = "单规格工程耗材装"
    if "尼龙铲型" in category:
        lead += "，定位绝缘快速插拔连接"
    elif "插簧" in category:
        lead += "，定位黄铜公母插簧连接"
    elif "管型" in category:
        lead += "，定位线芯端头整理与端子排接线"
    return lead + ("，主打" + "、".join(themes[:4]) if themes else "")


base.visual_hypothesis = insulated_visual_hypothesis
base.positioning = insulated_positioning


if __name__ == "__main__":
    base.main()
