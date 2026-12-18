#!/usr/bin/env python3
"""글자 가드 — 인쇄본에 네모(?)와 컬러 이모지가 찍히지 않게 한다 (2026-12-07).

사고: 종말론 6장 「창세기 2장 7절 ↔ 요한계시록 2장 7절」 제목과 요약의 ↔ 가 네모 물음표로 찍혔다.
  ↔ 는 본문 글꼴(Apple SD Gothic Neo)에 있다. pandoc 이 HTML 로 바꾸며 ↔ 뒤에 변형 선택자(U+FE0E)를
  몰래 붙였고, 글꼴이 그 조합을 못 그려 .LastResort(네모)로 떨어졌다. 같은 날 마귀론·종교개혁 PDF 에도
  같은 네모가 있었고, 종말론 5장 ⚠️ 는 Apple Color Emoji(컬러)로 찍혀 있었다.

처리(fix): ① 변형 선택자 U+FE0E·U+FE0F 를 지운다.
           ② 본문 글꼴에 없는 글자는 흑백 대체 글꼴 중 그 글자를 가진 첫 글꼴로 감싼다.
           ③ 어느 글꼴에도 없으면 SUBST 표의 글자로 바꾸고, 표에도 없으면 보고한다(그대로 두면 네모).
검사(check): 최종 PDF 에 .LastResort(네모)·Apple Color Emoji(컬러 이모지)가 박혀 있으면 쪽 번호와 함께 ❌, 종료 코드 1.

사용: glyph_guard.py fix <html>...    제자리 수정
      glyph_guard.py check <pdf>...   검사
"""
import os, re, subprocess, sys
from fontTools.ttLib import TTCollection, TTFont


def _cmap(path):
    if not os.path.exists(path): return set()
    fonts = TTCollection(path).fonts if path.endswith('.ttc') else [TTFont(path)]
    s = set()
    for f in fonts: s |= set(f.getBestCmap() or {})
    return s


BODY = _cmap('/System/Library/Fonts/AppleSDGothicNeo.ttc')                    # 본문·제목 글꼴
OL_RE = re.compile(r'[֐-׿יִ-ﭏͰ-Ͽἀ-῿]')  # render_bw 의 원어 글꼴(.ol) 구간
OL = (_cmap('/System/Library/Fonts/ArialHB.ttc') | _cmap('/System/Library/Fonts/Supplemental/Arial.ttf')
      | _cmap('/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
FALLBACK = [   # 흑백 대체 글꼴(컬러 이모지 글꼴은 넣지 않는다)
    ('gg1', 'Apple Symbols', _cmap('/System/Library/Fonts/Apple Symbols.ttf')),
    ('gg2', 'STIXGeneral', _cmap('/System/Library/Fonts/Supplemental/STIXGeneral.otf')),
    ('gg3', 'Arial Unicode MS', _cmap('/Library/Fonts/Arial Unicode.ttf') or _cmap('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')),
]
SUBST = {   # 어느 글꼴에도 없는 글자 → 바꿀 글자(새로 걸리면 여기에 더한다)
}
IGNORE = re.compile(r'[\s­​-‏ - ⁠-⁤﻿]')
CSS = '<style>' + ''.join(f'.{c}{{font-family:"{fam}";font-style:normal}}' for c, fam, _ in FALLBACK) + '</style>'
BAD_FONTS = ('LastResort', 'Apple-Color-Emoji', 'AppleColorEmoji')


def _ok(ch):
    o = ord(ch)
    return bool(IGNORE.match(ch)) or (o in OL if OL_RE.match(ch) else o in BODY)


def fix_html(h):
    """(고친 HTML, 보고 문자열). 본문(<body> 뒤) 글자만 본다."""
    h = h.replace('︎', '').replace('️', '')
    if '<body' not in h: return h, ''
    hd, bd = h.split('<body', 1)
    used, lost = {}, {}

    def text(m):
        out = []
        for ch in m.group(2):
            if _ok(ch): out.append(ch); continue
            if ch in SUBST: used[ch] = 'SUBST'; out.append(SUBST[ch]); continue
            fb = next((c for c, _, cm in FALLBACK if ord(ch) in cm), None)
            if fb: used[ch] = fb; out.append(f'<span class="{fb}">{ch}</span>')
            else: lost[ch] = lost.get(ch, 0) + 1; out.append(ch)
        return m.group(1) + ''.join(out)

    parts = re.split(r'(<style.*?</style>|<script.*?</script>)', bd, flags=re.S)
    bd = ''.join(p if p.startswith(('<style', '<script')) else re.sub(r'(>)([^<]+)', text, p) for p in parts)
    if used: hd = hd.replace('</head>', CSS + '</head>', 1)
    rep = ' '.join(f'{ch}(U+{ord(ch):04X})→{w}' for ch, w in used.items())
    if lost: rep += ' ❌글꼴없음: ' + ' '.join(f'{ch}(U+{ord(ch):04X})×{n}' for ch, n in lost.items())
    return hd + '<body' + bd, rep


def _fonts(pdf):
    return subprocess.run(['pdffonts', pdf], capture_output=True, text=True).stdout


def check_pdf(pdf):
    """네모·컬러 이모지 글꼴이 없으면 True. 있으면 쪽 번호를 찍고 False."""
    if not any(f in _fonts(pdf) for f in BAD_FONTS):
        print(f'[글자 가드] ✅ 네모·컬러 이모지 0 — {os.path.basename(pdf)}')
        return True
    from pypdf import PdfReader
    def used(res, data, depth=0):   # 내용 스트림의 Tf 가 실제로 부른 글꼴 이름만(자원 목록엔 안 쓰는 글꼴도 섞여 있다)
        res = res.get_object() if res else {}
        fonts = (res.get('/Resources', res).get('/Font') or {}) if res else {}
        fonts = fonts.get_object() if hasattr(fonts, 'get_object') else fonts
        keys = {k.decode('latin-1') for k in re.findall(rb'(/[^\s/\[\]()<>]+)\s+[\d.]+\s+Tf', data)}
        names = {str(fonts[k].get_object().get('/BaseFont', '')) for k in keys if k in fonts}
        xo = (res.get('/XObject') or {}) if res else {}
        if depth < 3:
            for k in set(re.findall(rb'(/[^\s/\[\]()<>]+)\s+Do', data)):
                x = xo.get(k.decode('latin-1')) if xo else None
                if x is not None and x.get_object().get('/Subtype') == '/Form':
                    x = x.get_object(); names |= used(x.get('/Resources'), x.get_data(), depth + 1)
        return names
    bad = []
    for i, pg in enumerate(PdfReader(pdf).pages, 1):
        c = pg.get_contents()
        if c is not None and any(f in n for n in used(pg.get('/Resources'), c.get_data()) for f in BAD_FONTS): bad.append(i)
    print(f'[글자 가드] ❌ 네모 또는 컬러 이모지 — {os.path.basename(pdf)} {len(bad)}쪽: {bad[:30]}')
    return False


if __name__ == '__main__':
    cmd, files = sys.argv[1], sys.argv[2:]
    if cmd == 'fix':
        for f in files:
            h, rep = fix_html(open(f, encoding='utf-8').read())
            open(f, 'w', encoding='utf-8').write(h)
            if rep: print(f'[글자 가드] {os.path.basename(f)}: {rep}')
    elif cmd == 'check':
        sys.exit(0 if all([check_pdf(f) for f in files]) else 1)
