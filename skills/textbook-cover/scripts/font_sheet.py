#!/usr/bin/env python3
"""후보 글꼴을 레퍼런스 제목 크롭 옆에 같은 크기로 나란히 렌더한다 (headless).

글꼴을 "느낌상" 고르면 틀린다. 레퍼런스 글자와 눈으로 맞대 보는 시트를 먼저 만든다.

사용:
  font_sheet.py --text "아주<br>오래된<br>질문들" --fonts fonts/Hahmlet-Light.woff2 fonts/MaruBuri-Light.woff2 \
      --ref ref/ref_1.png --crop 235,65,400,245 --size 92 --bg "#aebbc2" --fg "#111" --out sheet.png
  --vertical   세로쓰기(writing-mode: vertical-rl)로 비교
"""
import argparse
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--fonts", nargs="+", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--crop", help="x0,y0,x1,y1 (레퍼런스 픽셀)")
    ap.add_argument("--size", type=int, default=90)
    ap.add_argument("--box", default="360x420", help="칸 크기 WxH")
    ap.add_argument("--bg", default="#ffffff")
    ap.add_argument("--fg", default="#111111")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--out", default="font_sheet.png")
    a = ap.parse_args()

    out = Path(a.out).resolve()
    bw, bh = map(int, a.box.split("x"))
    cells = []
    if a.ref:
        im = Image.open(a.ref).convert("RGB")
        if a.crop:
            im = im.crop(tuple(int(v) for v in a.crop.split(",")))
        s = min(bw / im.width, bh / im.height)  # 작은 크롭도 칸 크기까지 키워 같은 눈높이로 본다
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        refp = out.with_name(out.stem + "_refcrop.png")
        im.save(refp)
        cells.append(f'<div class=c><img src="{refp.as_uri()}"><p>REF</p></div>')
    css = ""
    for i, f in enumerate(a.fonts):
        p = Path(f).resolve()
        css += f"@font-face{{font-family:'f{i}';src:url('{p.as_uri()}')}}\n"
        cells.append(f"<div class=c><div class=t style=\"font-family:'f{i}'\">{a.text}</div><p>{p.stem}</p></div>")
    wm = "writing-mode:vertical-rl;" if a.vertical else ""
    html = f"""<!doctype html><meta charset=utf-8><style>{css}
body{{margin:0;padding:16px;background:#fff;display:flex;flex-wrap:wrap;gap:16px;width:{(bw + 16) * 5}px}}
.c p{{font:12px sans-serif;margin:4px 0;color:#555}}
.t{{width:{bw}px;height:{bh}px;box-sizing:border-box;padding:8px;background:{a.bg};color:{a.fg};font-size:{a.size}px;line-height:1.2;overflow:hidden;{wm}}}
</style>{''.join(cells)}"""
    tmp = out.with_suffix(".html")
    tmp.write_text(html)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": (bw + 16) * 5 + 32, "height": 600})
        pg.goto(tmp.as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(out), full_page=True)
        b.close()
    print(out)


if __name__ == "__main__":
    main()
