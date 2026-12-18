#!/usr/bin/env python3
"""교재 펼침면(뒷날개·뒤표지·책등·앞표지·앞날개) 찍어내기.

python3 build.py <책.json> [<책.json> ...] [--workdir DIR] [--no-png]
  - 책.json: assets/data/books/<책>.json 형식 (README는 SKILL.md)
  - workdir: fonts/ · art/ 가 있는 표지 작업 폴더. HTML은 여기에, PNG는 workdir/out3/ 에 쓴다.
  - 끝나면 workdir/board_spread.html (전체 펼침면) 과 workdir/board_check.html (사용자 검증용:
    그림 · 앞뒤 문구 · 수록 내용만) 을 다시 만든다.
"""
import argparse, colorsys, html, json, os, re, shutil, sys
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
DATA = SK / 'assets' / 'data'
ASSETS = SK / 'assets'
WORKDIR_NOW = Path('.')
DEFAULT_WORKDIR = os.environ.get('SPREAD_WORKDIR', '')  # 표지 작업 폴더. --workdir 또는 SPREAD_WORKDIR 환경변수로 준다

ITEM = '<div style="padding-left:1em;text-indent:-1em;margin-bottom:6px">· {}</div>'
SE = ('<div class="se"><img src="{thumb}"><div class="st"><div class="tt">{title}{sub}</div>'
      '<div class="hk">{hook}</div><div class="sd">{desc}</div><div class="ss">출간 · {pub}</div></div></div>')


def br(lines):
    return '<br>'.join(lines)


def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def color_dist(a, b):
    """두 색이 얼마나 다른지 (0~1). 색상(hue) 차이를 크게 본다."""
    ha, la, sa = colorsys.rgb_to_hls(*hex2rgb(a))
    hb, lb, sb = colorsys.rgb_to_hls(*hex2rgb(b))
    dh = min(abs(ha - hb), 1 - abs(ha - hb)) * 2  # 0~1
    return max(dh, abs(la - lb) * 1.5, abs(sa - sb) * 0.6)


def check_unique(book):
    """그림·색이 다른 책과 겹치는지 registry 기준으로 검사. 겹치면 이유 목록을 돌려준다."""
    reg = json.load(open(DATA / 'registry.json'))
    probs = []
    for k, v in reg['books'].items():
        if k == book['key'] or v.get('status') == '견본':   # 엔진 예시 책은 검사하지 않는다
            continue
        if v.get('symbol') == book['symbol']:
            probs.append(f"그림 '{book['symbol']}' 이(가) {k} 와 같음")
        d = color_dist(v['accent'], book['accent'])
        if d < reg['min_color_dist']:
            probs.append(f"강조색 {book['accent']} 이(가) {k}({v['accent']}) 와 너무 비슷함 (차이 {d:.2f} < {reg['min_color_dist']})")
    return probs


def build_html(book, common, cat):
    head = (ASSETS / 'head.html').read_text()
    head = head.replace('{{TITLE}}', html.escape(book['title'])).replace('#3b8f3a', book['accent'])
    acc, spine, sub, cacc, dacc = book['accent'], book['spine_bg'], book['spine_sub'], book['copy_accent'], book['dot_accent']
    pub = common['publisher']

    # 뒷날개: 카탈로그 순서에서 자기 책 빼고 6권
    keys = [k for k in cat['order'] if k != book['key']][:6]
    ses = []
    for k in keys:
        e = cat['books'][k]
        ses.append(SE.format(thumb=e['thumb'], title=e['title'],
                             sub=f' <span class="pp">{e["sub"]}</span>' if e.get('sub') else '',
                             hook=e['hook'], desc=e['desc'], pub=pub))
    flap = ('  <div class="zone bio fl" style="left:18px;width:540px;padding:96px 38px 96px 24px;box-sizing:border-box;display:flex;flex-direction:column">\n'
            f'    <div style="text-align:center;font:900 44px NotoSansKR;color:{acc};letter-spacing:.04em">함께 보면 좋은 책</div>\n'
            f'    <div class="fl-list">{"".join(ses)}</div>\n  </div>\n')

    b = book['back']
    back = ('  <div class="zone" style="left:558px;width:1260px">\n'
            f'    <div class="abs c" style="left:0;right:0;top:110px;font:700 52px/1.55 ChosunMyungjo;color:#1a1a1a;-webkit-text-stroke:1.4px #1a1a1a">{br(b["top"])}</div>\n'
            '    <svg class="abs" style="left:0;top:270px" width="1260" height="400" viewBox="-130 220 1260 400" id="dotsB"></svg>\n'
            f'    <div class="abs" style="left:150px;top:700px;font:700 64px/1.45 NotoSansKR;color:#222;letter-spacing:-.01em">{br(b["heading"])}</div>\n'
            f'    <div class="abs" style="left:150px;top:910px;font:700 44px/1.6 NotoSansKR;color:{acc}">{common["list_title"]}</div>\n'
            '    <div class="abs" style="left:150px;top:1010px;width:960px;font:400 26px/1.62 NotoSansKR;color:#333;border-top:3px solid #ddd;padding-top:20px;word-break:keep-all">'
            + ''.join(ITEM.format(t) for t in b['items']) + '</div>\n'
            f'    <div class="abs" style="left:150px;top:1545px;font:700 30px NotoSansKR;color:#222">{common["author"]} <span style="font-weight:400;color:#666">{common["author_title"]}</span></div>\n'
            '  </div>\n')

    # 책등: 제목 길이에 맞춰 크기·위치 자동 (짧으면 크게, 길면 작게, 저자는 제목 끝 아래)
    n = len(book['title'])
    if n <= 4:
        ts, tt = 76, 260
    else:
        ts, tt = min(68, int(640 / n)), 200
    at = max(760, tt + n * ts + 136)
    sl = 18 + max(0, (68 - ts) // 2)
    spine_html = (f'  <div class="zone" style="left:1818px;width:114px;background:{spine}">\n'
                  f'    <div class="abs vt" style="left:{sl}px;top:{tt}px;font:700 {ts}px/1 KMU80;color:#fff;letter-spacing:.02em">{book["title"]}</div>\n'
                  f'    <div class="abs vt" style="left:34px;top:{at}px;font:700 30px/1 NotoSansKR;color:#fff;letter-spacing:.1em">{common["author"]}</div>\n'
                  f'    <div class="abs vt" style="left:34px;top:1450px;font:600 22px/1 NotoSansKR;color:{sub};letter-spacing:.12em">{pub}</div>\n'
                  '  </div>\n')

    f = book['front']
    tl = book['title_lines']
    longest = max(len(t) for t in tl)
    if len(tl) == 1:
        fs = min(170, int(560 / longest))
        title_div = f'<div class="abs c" style="left:213px;width:577px;top:{700 + (170 - fs) // 2}px;font:700 {fs}px/1 KMU80;color:#151515;letter-spacing:.04em">{tl[0]}</div>'
    else:
        fs = min(122, int(560 / longest))
        title_div = f'<div class="abs c" style="left:213px;width:577px;top:{640 + int((122 - fs) * 1.22)}px;font:700 {fs}px/1.22 KMU80;color:#151515;letter-spacing:.01em">{br(tl)}</div>'
    myj = 'font:700 40px/1.55 ChosunMyungjo;letter-spacing:.01em'
    front = ('  <div class="zone" style="left:1932px;width:1260px;overflow:hidden">\n'
             '    <div class="abs" style="left:0;top:18px;width:1260px;height:1782px;overflow:hidden"><div id="d5" class="cover" style="background:#fbfaf6;position:absolute;left:0;top:0;width:1000px;height:1500px;transform-origin:0 0;transform:translate(36px,0) scale(1.188);overflow:visible">\n'
             f'  <div class="abs c" style="left:0;right:0;top:78px;{myj};color:#1a1a1a;-webkit-text-stroke:2.6px #1a1a1a">{br(book.get("front_top", common["front_top"]))}</div>\n'
             '  <svg class="abs" style="left:0;top:180px" width="1000" height="404" viewBox="0 180 1000 404" id="dots5"></svg>\n'
             '  <div class="abs" style="left:210px;top:660px;width:3px;height:272px;background:#222"></div>\n'
             '  <div class="abs" style="left:790px;top:660px;width:3px;height:272px;background:#222"></div>\n'
             f'  {title_div}\n'
             f'  <div class="abs" style="left:70px;top:1025px;font:700 40px/61px ChosunMyungjo;color:#1a1a1a;-webkit-text-stroke:1.1px #1a1a1a;letter-spacing:-.02em">{br(f["black"])}</div>\n'
             f'  <div class="abs" style="left:66px;top:1171px;font:700 32px/44px NotoSansKR;color:{cacc};letter-spacing:-.02em">{br(f["accent"])}</div>\n'
             + ('  <img src="art/author_cut.png" style="position:absolute;right:16px;bottom:0;width:390px;height:auto;display:block;-webkit-mask-image:linear-gradient(180deg,#000 0%,#000 66%,rgba(0,0,0,.55) 82%,transparent 100%)">\n' if (WORKDIR_NOW / 'art/author_cut.png').exists() else '')
             + ''.join(f'  <div class="abs c" style="left:{54 + 193 * i}px;top:1285px;width:180px;height:180px;border-radius:50%;background:{book["accent"]};color:#fff;font:600 23px/1.32 NotoSansKR;letter-spacing:-.02em;display:flex;align-items:center;justify-content:center">{b}</div>\n' for i, b in enumerate(common['front_badges']))
             +              '</div></div>\n  </div>\n')

    js = (ASSETS / 'symbols.js').read_text()
    script = (f'<script>\n{js}\n'
              f'drawSymbol(document.getElementById("dots5"),{json.dumps(book["symbol"])},{json.dumps(dacc)});\n'
              f'drawHalo(document.getElementById("dotsB"),{json.dumps(dacc)});\n</script>')

    return (head + '<div id="sp">\n  <!-- 구역: 뒷날개 18–558 / 뒤표지 558–1818 / 책등 1818–1932 / 앞표지 1932–3192 / 앞날개 3192–3732 (px, 6px=1mm, 도련 18px) -->\n'
            + flap + back + spine_html + front
            + (ASSETS / 'front_flap.html').read_text() + (ASSETS / 'guides.html').read_text()
            + '</div>\n' + script + '</body></html>')


def render(workdir, slugs):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    (workdir / 'out3').mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        for s in slugs:
            pg = b.new_page(viewport={'width': 3750, 'height': 1818})
            pg.goto((workdir / f'spread_{s}.html').as_uri(), wait_until='networkidle')
            pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(1000)
            out = workdir / 'out3' / f'spread_{s}.png'
            pg.locator('#sp').screenshot(path=str(out)); pg.close()
            im = Image.open(out)
            im.crop((1932, 18, 3192, 1800)).resize((330, 467)).save(workdir / 'art' / 'thumbs' / f'{s}-spread.png')
            im.crop((1932, 240, 3192, 760)).save(workdir / 'out3' / f'check_{s}_symbol.png')
        b.close()


def boards(workdir):
    books = sorted(DATA.joinpath('books').glob('*.json'))
    common = json.load(open(DATA / 'common.json'))
    css = ('body{margin:0;padding:24px 16px;background:#f2f1ec;font-family:Pretendard,"Noto Sans KR",sans-serif;color:#1a1a1a}'
           'h2{font-size:22px;margin:36px 0 10px}img{max-width:100%;display:block;background:#fff;box-shadow:0 3px 14px rgba(0,0,0,.15)}'
           '.g{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;align-items:start}'
           '.cd{background:#fff;border-radius:8px;padding:16px 20px}.cd h3{margin:0 0 8px;font-size:15px;color:#888}'
           '.cd p{margin:4px 0;font-size:20px;line-height:1.5}.cd ol{margin:0;padding-left:1.4em;font-size:19px;line-height:1.65}'
           '@media(max-width:800px){.g{grid-template-columns:1fr}}')
    head = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TITLE</title><style>' + css + '</style></head><body>'
    full, chk = [head.replace('TITLE', '표지 펼침면 시안')], [head.replace('TITLE', '표지 검증')]
    for f in books:
        bk = json.load(open(f)); s = bk['slug']
        if not (workdir / 'out3' / f'spread_{s}.png').exists():
            continue
        full.append(f'<h2>{bk["title"]} · 펼침면</h2><img src="out3/spread_{s}.png">')
        fr, bc = bk['front'], bk['back']
        chk.append(f'<h2>{bk["title"]}</h2><div class="g"><div><img src="out3/check_{s}_symbol.png"></div><div>'
                   f'<div class="cd"><h3>앞표지 문구</h3><p>{br(common["front_top"])}</p><p>{br(fr["black"])}</p><p style="color:{bk["copy_accent"]}">{br(fr["accent"])}</p></div>'
                   f'<div class="cd" style="margin-top:12px"><h3>뒤표지 문구</h3><p>{br(bc["top"])}</p><p><b>{br(bc["heading"])}</b></p></div></div></div>'
                   f'<div class="cd" style="margin-top:12px"><h3>{common["list_title"]}</h3><ol>' + ''.join(f'<li>{t}</li>' for t in bc['items']) + '</ol></div>')
    (workdir / 'board_spread.html').write_text(''.join(full) + '</body></html>')
    (workdir / 'board_check.html').write_text(''.join(chk) + '</body></html>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('books', nargs='+')
    ap.add_argument('--workdir', default=DEFAULT_WORKDIR)
    ap.add_argument('--no-png', action='store_true')
    ap.add_argument('--allow-dup', action='store_true', help='그림·색 겹침 검사를 경고로만')
    a = ap.parse_args()
    if not a.workdir:
        sys.exit('표지 작업 폴더가 필요하다: --workdir <폴더> 또는 SPREAD_WORKDIR=<폴더> (fonts/ · art/ 가 있는 폴더)')
    workdir = Path(a.workdir).resolve(); (workdir / 'art/thumbs').mkdir(parents=True, exist_ok=True); (workdir / 'out3').mkdir(exist_ok=True)
    global WORKDIR_NOW; WORKDIR_NOW = workdir
    if not (workdir / 'fonts').exists() and (ASSETS / 'fonts').exists():   # 글꼴: assets/fonts에 받아 두면 작업 폴더로 복사(받는 법 assets/FONTS.md)
        shutil.copytree(ASSETS / 'fonts', workdir / 'fonts')
    if not (workdir / 'fonts').exists():
        print('글꼴 없음: 시스템 글꼴로 찍는다. 표지 글꼴은 assets/FONTS.md대로 받는다')
    common = json.load(open(DATA / 'common.json')); cat = json.load(open(DATA / 'catalog.json'))
    common['front_badges'] = [b for b in common['front_badges'] if '배지 문구' not in b and '견본' not in b and '배지<br>' not in b]   # 엔진 견본 배지는 안 찍는다
    for d in [workdir, *workdir.resolve().parents]:   # 저자 정보는 머리말_취향.md 한 곳에서(있으면 common.json보다 먼저)
        t = d / '머리말_취향.md'
        if t.exists():
            kv = dict(re.findall(r'^- ([^:\n]+?):[ \t]*(.*)$', t.read_text(encoding='utf-8'), re.M))
            if kv.get('저자', '').strip(): common['author'] = kv['저자'].strip()
            if (kv.get('소속', '') + kv.get('직함', '')).strip(): common['author_title'] = f"{kv.get('소속', '').strip()} {kv.get('직함', '').strip()}".strip()
            if kv.get('출판사', '').strip(): common['publisher'] = kv['출판사'].strip()
            if kv.get('표지 배지', '').strip(): common['front_badges'] = [f'<span>{x.strip()}</span>' for x in kv['표지 배지'].split('/') if x.strip()]
            break
    slugs = []
    for bp in a.books:
        book = json.load(open(bp))
        probs = check_unique(book)
        if probs:
            print('겹침:', *probs, sep='\n  ')
            if not a.allow_dup:
                sys.exit(1)
        (workdir / f'spread_{book["slug"]}.html').write_text(build_html(book, common, cat))
        slugs.append(book['slug'])
        print('html', workdir / f'spread_{book["slug"]}.html')
    if not a.no_png:
        render(workdir, slugs)
    boards(workdir)
    print('board', workdir / 'board_spread.html')
    print('check', workdir / 'board_check.html')


if __name__ == '__main__':
    main()
