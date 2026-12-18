#!/usr/bin/env python3
"""covers.html 의 .cover 요소들을 headless로 찍고, 전체샷 보드와 1:1 비교 보드를 만든다.

사용:
  render_covers.py <표지시안 폴더> [--html covers.html] [--refs ref] [--out out] [--only 2 3]

결과:
  out/cover_N.png  (1000×1500 CSS px × DPR 2 = 2000×3000)
  out/board.png    전체샷: 시안을 한 줄로, 그림자
  out/compare.png  윗줄 레퍼런스 / 아랫줄 시안, 같은 높이, 번호 라벨
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

BG = (233, 231, 227)


def label_font(size):
    for p in [Path.home() / "Library/Fonts/Pretendard-Bold.otf", Path("/System/Library/Fonts/AppleSDGothicNeo.ttc")]:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def ref_files(d):
    fs = [p for p in Path(d).glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    return sorted(fs, key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--html", default="covers.html")
    ap.add_argument("--refs", default="ref")
    ap.add_argument("--out", default="out")
    ap.add_argument("--only", nargs="*", type=int)
    a = ap.parse_args()

    root = Path(a.dir).resolve()
    out = root / a.out
    out.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 1200, "height": 1600}, device_scale_factor=2)
        pg.goto((root / a.html).as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(800)
        covers = pg.locator(".cover")
        n = covers.count()
        for i in range(n):
            if a.only and (i + 1) not in a.only:
                continue
            covers.nth(i).screenshot(path=str(out / f"cover_{i + 1}.png"))
        b.close()

    ours = [Image.open(out / f"cover_{i + 1}.png").convert("RGB") for i in range(n) if (out / f"cover_{i + 1}.png").exists()]

    # 전체샷
    W, H, G = 600, 900, 80
    board = Image.new("RGB", (G + len(ours) * (W + G), H + 2 * G), BG)
    for i, im in enumerate(ours):
        im = im.resize((W, H), Image.LANCZOS)
        x, y = G + i * (W + G), G
        sh = Image.new("RGBA", (W + 60, H + 60), (0, 0, 0, 0))
        sh.paste((0, 0, 0, 70), (30, 30, W + 30, H + 30))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        board.paste(sh, (x - 22, y - 18), sh)
        board.paste(im, (x, y))
    board.save(out / "board.png")

    # 1:1 비교
    refs = [Image.open(p).convert("RGB") for p in ref_files(root / a.refs)]
    if refs:
        RH, PAD, LAB = 900, 60, 70
        f = label_font(30)
        refs = [r.resize((int(r.width * RH / r.height), RH), Image.LANCZOS) for r in refs]
        oo = [o.resize((RH * o.width // o.height, RH), Image.LANCZOS) for o in ours]
        k = max(len(refs), len(oo))
        colw = [max(refs[i].width if i < len(refs) else 0, oo[i].width if i < len(oo) else 0) for i in range(k)]
        cmp_ = Image.new("RGB", (PAD + sum(w + PAD for w in colw), PAD + 2 * (LAB + RH + PAD)), BG)
        d = ImageDraw.Draw(cmp_)
        x = PAD
        for i, w in enumerate(colw):
            if i < len(refs):
                d.text((x, PAD), f"REF {i + 1}", font=f, fill=(90, 86, 80))
                cmp_.paste(refs[i], (x + (w - refs[i].width) // 2, PAD + LAB))
            y2 = PAD + LAB + RH + PAD
            if i < len(oo):
                d.text((x, y2), f"시안 {i + 1}", font=f, fill=(90, 86, 80))
                cmp_.paste(oo[i], (x + (w - oo[i].width) // 2, y2 + LAB))
            x += w + PAD
        cmp_.save(out / "compare.png")
    print(f"covers={len(ours)} refs={len(refs)} → {out}/board.png, compare.png")


if __name__ == "__main__":
    main()
