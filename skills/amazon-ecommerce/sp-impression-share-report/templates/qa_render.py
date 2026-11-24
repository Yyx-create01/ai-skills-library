# -*- coding: utf-8 -*-
"""
配图渲染质检：① 画布越界/裁切 ② 内容与页脚重叠（只查越界会漏掉第 ② 条！）

用法：
    /usr/bin/python3 qa_render.py <build_module.py> [JOBS 变量名，默认 JOBS]

被检模块需暴露 JOBS = [(rel_path, html, width, height, tag), ...]（出图脚手架就是这个形状）。
退出码：0 = 全部通过；1 = 有问题的图（可直接用于 rebuild_all.sh 的串联）。

为什么需要脚本而不是只看图：越界能看出来，但「图注压在页脚上」这种 2–20px 的重叠
肉眼容易放过（实测 1200×760 时图注 bottom=733 / 页脚 top=712，两者叠在一起而越界检测全绿）。
"""
import sys
import os
import importlib.util
from playwright.sync_api import sync_playwright

CHECK_JS = """() => {
  const out = [];
  const c = document.querySelector('.canvas');
  const cw = c.clientWidth, ch = c.clientHeight;
  const inner = document.querySelector('.inner');
  if (inner.scrollHeight > ch + 1 || inner.scrollWidth > cw + 1)
    out.push(`INNER 溢出: ${inner.scrollHeight}/${ch}`);
  const foot = document.querySelector('.foot');
  const ftop = foot ? foot.getBoundingClientRect().top : ch;
  let worst = null;
  document.querySelectorAll('.canvas *').forEach(el => {
    if (el.closest('.foot') || el.closest('.badge')) return;
    // .inner 是 inset:0 的全屏容器，会被误报；SVG 包装层同理
    if (el.classList.contains('inner') || el.tagName === 'SVG') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    if (r.bottom > ch + 1) out.push(`越界: ${el.tagName}.${el.className} bottom=${Math.round(r.bottom)}/${ch}`);
    if (r.bottom > ftop - 6) {
      const tag = el.tagName + '.' + String(el.className || '').split(' ')[0];
      if (!worst || r.bottom > worst.bottom)
        worst = {tag, bottom: Math.round(r.bottom), text: String(el.textContent || '').slice(0, 18)};
    }
  });
  if (worst) out.push(`与页脚重叠: ${worst.tag} bottom=${worst.bottom} footerTop=${Math.round(ftop)} 「${worst.text}」`);
  // ③ 段内文字被裁切：窄色块里放长文案（白色极简版高发），溢出检测抓不到
  document.querySelectorAll('.stack > div, .pill, .node .t, .node .d, .brow .bv, .formula .f').forEach(el => {
    if (el.scrollWidth > el.clientWidth + 2)
      out.push(`文字被裁切: ${el.tagName}.${String(el.className||'').split(' ')[0]} ` +
               `scroll=${el.scrollWidth}/client=${el.clientWidth} 「${String(el.textContent||'').trim().slice(0,20)}」`);
  });
  return out.slice(0, 8);
}"""


def load_jobs(mod_path, attr="JOBS"):
    spec = importlib.util.spec_from_file_location("build_mod", mod_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build_mod"] = mod
    spec.loader.exec_module(mod)
    return getattr(mod, attr)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    jobs = load_jobs(os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "JOBS")
    bad = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1300, "height": 900}, device_scale_factor=1)
        for rel, html, w, h, _tag in jobs:
            pg.set_viewport_size({"width": w, "height": h})
            pg.set_content(html)
            pg.wait_for_timeout(60)
            issues = pg.evaluate(CHECK_JS)
            if issues:
                bad += 1
                print("⚠️  " + rel)
                for i in issues:
                    print("     " + i)
            else:
                print("✅ " + rel)
        b.close()
    print("\n有问题的图：%d / %d" % (bad, len(jobs)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
