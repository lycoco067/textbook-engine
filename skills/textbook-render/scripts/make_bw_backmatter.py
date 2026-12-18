#!/usr/bin/env python3
"""흑백본 앞·뒷부속 쪽 생성 — 반표제지 · 성구 색인 · 용어 해설. render_bw.py 가 book.conf 플래그로 부른다.

  BW_HALFTITLE="1"      표지 뒤에 백지(앞면지) + 반표제지(책 제목만)
  BW_VERSE_INDEX="1"    본문 PDF 에서 장·절 인용을 찾아 성구 색인(쪽수 = 본문 쪽번호)
  BW_GLOSSARY="용어해설.json"   BOOK_ROOT 기준 파일. [{"term","def","ch"}] — def 는 챕터 본문의 문장 그대로여야 한다
                       (본문에 없는 문장이면 그 항목은 빼고 경고한다. 풀이는 새로 쓰지 않는다)

새 글은 짓지 않는다. 쪽수·구절·정의 문장은 전부 본문 PDF 와 원고에서 뽑는다.
글꼴·제목 꼴은 common-backmatter(성구 색인·용어 해설)과 common-preface CSS 그대로.
"""
import html
import glyph_guard
import json
import os
import re
import subprocess
from pathlib import Path

CSS_BACK = """
@page { size: A4; margin: 2.2cm 2cm 1.8cm; @bottom-center { content: none; } }
body { font-family: "Apple SD Gothic Neo", sans-serif; color: #000; font-size: 9.5pt; line-height: 1.5; font-weight: 500; }
.head-en { font-size: 8.5pt; letter-spacing: .28em; font-weight: 700; }
h1 { font-size: 22pt; font-weight: 900; letter-spacing: .08em; margin: .1em 0; }
.headrule { border-top: 2px solid #000; margin: .45em 0 .6em; }
.note { font-size: 8pt; color: #333; margin-bottom: 1em; }
.cols { column-count: 2; column-gap: 1.2cm; }
h2 { font-size: 11pt; font-weight: 900; border-bottom: 1px solid #000; margin: .9em 0 .3em; break-after: avoid; }
.e { margin: 0 0 .22em; padding-left: 1em; text-indent: -1em; break-inside: avoid; }
.e b { font-weight: 900; }
.def { margin: 0 0 .8em; break-inside: avoid; }
.def b { font-weight: 900; font-size: 10.5pt; }
.def .src { font-size: 7.8pt; color: #444; }
"""

CSS_HALF = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&display=swap');
@page { size: A4; margin: 25mm; }
html, body { margin: 0; padding: 0; }
body { font-family: "Noto Serif KR", "Apple SD Gothic Neo", serif; color: #111; font-size: 11pt; line-height: 1.9; word-break: keep-all; }
h2.head { font-size: 20pt; font-weight: 700; letter-spacing: .1em; margin: 0 0 .2em; }
.half { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; height: 240mm; }
"""


def _weasy(weasy, html_text, out_pdf):
    src = str(out_pdf) + '.html'
    Path(src).write_text(glyph_guard.fix_html(html_text)[0], encoding='utf-8')   # 네모(?) 막기(2026-12-07)
    subprocess.run([weasy, '-e', 'utf-8', src, str(out_pdf)], check=True, capture_output=True)
    os.remove(src)
    return str(out_pdf)


def _page(title_en, title, body, note=''):
    return (f"<!DOCTYPE html><html lang='ko'><head><meta charset='UTF-8'><style>{CSS_BACK}</style></head><body>"
            f"<div class='head-en'>{title_en}</div><h1>{title}</h1><div class='headrule'></div>"
            + (f"<div class='note'>{note}</div>" if note else '') + body + '</body></html>')


def halftitle(weasy, title, out_pdf):
    body = f'<div class="half"><h2 class="head" style="margin:0">{html.escape(title)}</h2></div>'
    return _weasy(weasy, f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS_HALF}</style></head><body>{body}</body></html>', out_pdf)


def _ranges(nums):
    """[3,4,5,9] → '3–5, 9'"""
    nums, out, i = sorted(set(nums)), [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f'{nums[i]}–{nums[j]}')
        i = j + 1
    return ', '.join(out)


def verse_index(weasy, body_pdf, out_pdf):
    """본문 PDF 의 n 번째 면 = 찍힌 쪽번호 n. 장만 가리킨 것(계 12장)은 구절 색인이 아니라서 뺀다."""
    from render_bw import BIBLE, REF  # 순환 import 를 피해 호출 시점에 가져온다
    order = BIBLE.split('|')
    raw = subprocess.run(['pdftotext', str(body_pdf), '-'], capture_output=True, text=True, check=True).stdout
    texts = [re.sub(r'\s+', ' ', p) for p in raw.split('\f')]
    idx = {}
    for n, t in enumerate(texts, 1):
        for m in REF.finditer(t):
            ref = re.sub(r'\s+', '', m.group(1))
            bm = re.match(r'(' + BIBLE + r')(\d+)(?::(\d+))?', ref)
            if not bm or ':' not in ref:
                continue
            idx.setdefault(f'{bm.group(1)} {ref[len(bm.group(1)):]}', []).append(n)

    def sort_key(key):
        b, rest = key.split(' ', 1)
        nums = [int(x) for x in re.findall(r'\d+', rest)[:2]] + [0, 0]
        return (order.index(b), nums[0], nums[1], rest)

    body, cur = "<div class='cols'>", None
    for key in sorted(idx, key=sort_key):
        b = key.split(' ')[0]
        if b != cur:
            body += f'<h2>{b}</h2>'; cur = b
        body += f"<div class='e'><b>{html.escape(key)}</b>&ensp;{_ranges(idx[key])}</div>"
    doc = _page('APPENDIX', '부록 — 성구 색인', body + '</div>',
                f'본문에 장·절로 인용된 성경 구절 {len(idx)}곳. 쪽수는 본문 쪽번호 기준.')
    _weasy(weasy, doc, out_pdf)
    return str(out_pdf), len(idx)


def _plain(s):
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'\*\*|__|`', '', s)
    s = re.sub(r'^>\s?', '', s, flags=re.M)
    return re.sub(r'\s+', ' ', s).strip()


def glossary(weasy, json_path, chapter_files, out_pdf):
    items = json.loads(Path(json_path).read_text(encoding='utf-8'))
    corpus = _plain('\n'.join(Path(f).read_text(encoding='utf-8') for f in chapter_files))
    good, bad = [], []
    for it in items:
        (good if _plain(it['def']) in corpus else bad).append(it)
    for it in bad:
        print('[용어 해설] 본문에 없는 정의 문장 — 뺌:', it['term'], '|', it['def'][:40])
    cho = 'ㄱㄱㄴㄷㄷㄹㅁㅂㅂㅅㅅㅇㅈㅈㅊㅋㅌㅍㅎ'

    def head(t):
        return '숫자' if t[0].isdigit() else cho[(ord(t[0]) - 0xAC00) // 588]

    good.sort(key=lambda it: (0 if it['term'][0].isdigit() else 1, it['term']))
    body, cur = '', None
    for it in good:
        h = head(it['term'])
        if h != cur:
            body += f'<h2>{h}</h2>'; cur = h
        body += (f"<div class='def'><b>{html.escape(it['term'])}</b><br>{html.escape(_plain(it['def']))} "
                 f"<span class='src'>(제{it['ch']}장)</span></div>")
    doc = _page('GLOSSARY', '용어 해설', "<div class='cols'>" + body + '</div>',
                f'용어 {len(good)}개. 풀이는 새로 쓰지 않고 본문의 정의 문장을 그대로 옮겼다. 괄호 = 출처 장.')
    _weasy(weasy, doc, out_pdf)
    return str(out_pdf), len(good), len(bad)
