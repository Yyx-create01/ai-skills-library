#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公共工具：路径、读写、文本统计、JEV 可选调用、色值对比度。仅用标准库。"""
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, "demo")
CONFIG = os.path.join(ROOT, "config")


def load_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def dump_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def write_text(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def read_text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def cjk_len(s):
    """按「中文一字=1、英文一词=1」估长度，用于校验标题字数。"""
    n = 0
    for _tok in re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9%.]+", s or ""):
        n += 1
    return n


def norm_text(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"[^0-9a-z\u4e00-\u9fff ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def text_hash(s):
    import hashlib
    return hashlib.md5(norm_text(s).encode("utf-8")).hexdigest()


def char_count(s):
    return len(re.sub(r"\s", "", s or ""))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(hex_a, hex_b):
    la, lb = _luminance(hex_to_rgb(hex_a)), _luminance(hex_to_rgb(hex_b))
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


# ---------------- JEV（可选；无凭据自动降级，绝不给假分数） ----------------

def _jev_key():
    return os.environ.get("TYPESAFE_API_KEY") or os.environ.get("JEV_API_KEY") or ""


def jev_available():
    return bool(_jev_key())


def jev_classify(items, question, base_url=None, timeout=40):
    """用 JEV 对一批文本做类型化判定。返回 (ok, results, reason)。
    拿不到凭据 / 请求失败 → ok=False，调用方必须明说「本次没有结论」。"""
    key = _jev_key()
    if not key:
        return False, None, "未检测到 JEV 凭据，本次没有结论（规则结果照常输出）"
    try:
        import urllib.request
        url = (base_url or os.environ.get("JEV_BASE_URL")
               or "https://api.typesafe.ai/v1/systemone")
        payload = {"question": question, "items": items}
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
            method="POST")
        resp = json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())
        return True, resp.get("results", resp), "ok"
    except Exception as e:  # noqa: BLE001
        return False, None, f"JEV 调用失败（{type(e).__name__}），本次没有结论"


def resolve_input(args):
    if getattr(args, "demo", False) or not getattr(args, "input", None):
        return os.path.join(DEMO, "input")
    return os.path.abspath(os.path.expanduser(args.input))


def resolve_out(args):
    if getattr(args, "out", None):
        return os.path.abspath(os.path.expanduser(args.out))
    if getattr(args, "demo", False):
        return os.path.join(DEMO, "output")
    return os.path.abspath(os.path.join(resolve_input(args), os.pardir, "output"))


def banner(step, title):
    print(f"\n[{step}] {title}")
