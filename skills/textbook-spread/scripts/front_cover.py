# 펼침면의 앞표지 구역만 고해상도로 떠서 각 책 종합본 PDF의 1쪽(표지)과 바꾼다.
# 사용: python3 front_cover.py assets/data/books/<책>.json [...]
#   책 JSON의 "book_pdfs"(lms 루트 기준 경로 목록)에 적힌 PDF마다 1쪽만 교체한다. 나머지 쪽은 그대로.
#   먼저 build.py 로 spread_<slug>.html 을 찍어 둬야 한다. 표지 작업 폴더는 SPREAD_WORKDIR 환경변수로 준다.
import json, os, sys
from pathlib import Path
from PIL import Image
from pypdf import PdfReader, PdfWriter

SKILL = Path(__file__).resolve().parent.parent
LMS = Path('.')
WORKDIR = Path(os.environ.get('SPREAD_WORKDIR', '')).resolve()  # build.py 와 같은 표지 작업 폴더. SPREAD_WORKDIR 환경변수로 준다
SCALE = 3  # 1260px(210mm) × 3 → 약 457dpi
FRONT = (1932, 18, 3192, 1800)  # 앞표지 재단 구역(px, build.py 구역 주석과 같음)


def shoot(slugs):
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        for s in slugs:
            pg = b.new_page(viewport={'width': 3750, 'height': 1818}, device_scale_factor=SCALE)
            pg.goto((WORKDIR / f'spread_{s}.html').as_uri(), wait_until='networkidle')
            pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(1000)
            full = WORKDIR / 'out3' / f'_hires_{s}.png'
            pg.locator('#sp').screenshot(path=str(full)); pg.close()
            png = WORKDIR / 'out3' / f'front_{s}.png'
            Image.open(full).crop(tuple(v * SCALE for v in FRONT)).convert('RGB').save(png)
            full.unlink()
            out[s] = png
        b.close()
    return out


def cover_pdf(png, w_pt, h_pt):
    pdf = png.with_suffix('.pdf')
    im = Image.open(png)
    im.save(pdf, 'PDF', resolution=im.width / (w_pt / 72))  # 폭을 PDF 쪽 폭(pt)에 맞춘다
    page = PdfReader(pdf).pages[0]
    page.scale_to(w_pt, h_pt)
    return page


def main(paths):
    books = [json.load(open(p)) for p in paths]
    pngs = shoot([b['slug'] for b in books])
    for b in books:
        for rel in b.get('book_pdfs', []):
            f = LMS / rel
            r = PdfReader(f)
            w, h = float(r.pages[0].mediabox.width), float(r.pages[0].mediabox.height)
            wr = PdfWriter()
            wr.add_page(cover_pdf(pngs[b['slug']], w, h))
            for pg in r.pages[1:]: wr.add_page(pg)
            tmp = f.with_suffix('.tmp.pdf'); wr.write(tmp); tmp.replace(f)
            print('표지 교체', b['key'], len(wr.pages), '쪽 →', rel)


if __name__ == '__main__':
    if not os.environ.get('SPREAD_WORKDIR'):
        sys.exit('표지 작업 폴더가 필요하다: SPREAD_WORKDIR=<폴더> python3 front_cover.py <책.json> ...')
    main(sys.argv[1:])
