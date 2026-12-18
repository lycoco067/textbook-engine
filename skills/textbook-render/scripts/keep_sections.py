#!/usr/bin/env python3
"""꼭지(h2) 중간 끊김 줄이기 — 장 끝 쪽 빈칸을 써서 쪽 아래에 걸린 꼭지를 다음 쪽 첫머리로 내린다.

계시록 2026-12-04 사용자: 꼭지 제목+두세 줄이 쪽 아래에 걸려 다음 쪽으로 잘리고, 그 장 끝 쪽 아래는 비어 있었다
(3→5쪽 5·7꼭지, 10→11쪽 7꼭지, 27→28쪽 2꼭지, 43→45쪽 8꼭지). 그 꼭지를 내리면 끝 쪽 빈칸이 채워지고 꼭지가 안 잘린다.

규칙(장마다, 2026-12-04 사용자 확정 B안):
  - 후보: 쪽 바닥(쪽 높이 START_MIN 아래)에서 시작해 다음 쪽으로 넘어가는 꼭지. 가장 아래에 걸린 것부터 시험한다.
  - 받아들이는 조건: 그 꼭지를 내렸을 때 쪽 바닥에 짧게 걸린 꼭지 수가 줄어든다. 장 쪽수는 늘어도 된다(계시록 시험: 바닥 걸림 17→1, 본문 216→219쪽).
  - 쪽 중간(START_MIN 위)에서 시작해 넘어가는 꼭지는 그대로 둔다(내리면 빈칸이 너무 크다).
장 단독 렌더는 책 안에서와 배치가 달라(계시록 4장 2꼭지) 책 전체를 한 번에 렌더한다. 장은 늘 새 쪽에서 시작해 서로 영향이 없으므로
한 번 렌더할 때 장마다 후보 하나씩을 같이 시험한다(렌더 횟수 = 장당 최대 후보 수 + 1).

사용(엔진 venv 의 python, weasyprint 필요):  python keep_sections.py body.html   → body.html 을 고쳐 쓰고 내린 꼭지를 출력
"""
import os
import re
import sys

from weasyprint import HTML

START_MIN = 0.7      # 꼭지 제목이 쪽 높이의 이 비율보다 아래에서 시작할 때만 내린다(위쪽이면 내리면 빈칸이 너무 크다)
SHORT_LINES = 0      # 0 보다 크면: 시작 쪽에 제목 + 본문 이 줄 수 이하만 걸린 꼭지도 내린다(시작 위치 무관). 두 번째 인자로 준다(계시록 2026-12-05 사용자 「12부턴 밑으로 내려야지」 93·109쪽 → 4)
TITLE_PX = 3.9 * 28.8   # 꼭지 제목 칸(위 여백 포함) 높이 어림, 본문 한 줄 = 28.8px
FORCE = {int(x) for x in os.environ.get('KEEP_FORCE', '').split(',') if x.strip()}   # book.conf BW_KEEP_FORCE: 이 장들은 뒤 꼭지가 대신 걸려도 내린다(앞 꼭지부터 차례로, 2026-12-10 종말론 저자 쪽정리 메모 「91쪽 3번 → 92쪽으로 … ~99쪽까지 정리」)
NOPUSH = {x.strip() for x in os.environ.get('KEEP_NOPUSH', '').split(',') if x.strip()}   # book.conf BW_KEEP_NOPUSH="20:8": 장:꼭지 — 내리면 장 끝에 몇 줄만 든 쪽이 생기는 꼭지는 내리지 않는다(2026-12-10 종말론 저자 「226쪽 5줄 → 225쪽으로 올리고」)
SEP = re.compile(r'(<div style="page-break-before: always;">\s*</div>)')
PUSH = ' style="break-before: page; page-break-before: always;"'


def mark(ch, ci):
    """장 첫머리·꼭지 제목·꼭지 끝(다음 꼭지 제목 앞, 장 끝)에 표지를 단다."""
    n = 0

    def h2(m):
        nonlocal n
        n += 1
        end = f'<div id="kse{ci}_{n - 1}" style="height:0"></div>' if n > 1 else ''
        attrs = re.sub(r'\s+id="[^"]*"', '', m.group(1))
        return f'{end}<h2 data-k="{ci}_{n}" id="ksh{ci}_{n}"{attrs}>'
    ch = re.sub(r'<h2([^>]*)>', h2, ch)
    return f'<div id="ksc{ci}" style="height:0"></div>' + ch + f'<div id="kse{ci}_{n}" style="height:0"></div>', n


def layout(html_text):
    doc = HTML(string=html_text).render()
    pos = {}
    for pi, p in enumerate(doc.pages):
        for k, v in p.anchors.items():
            if k.startswith('ks'):
                pos[k] = (pi, v[1], p.height)
        if SHORT_LINES:   # 쪽마다 마지막 글 아래 끝(꼭지가 시작 쪽에 얼마나 걸렸나 재는 데 쓴다)
            body = p._page_box.children[0].children[0]
            kids = [b for b in body.children if getattr(b, 'element', None) is not None]
            pos[f'_last{pi}'] = max((b.position_y + b.margin_top + b.border_height() for b in kids), default=0)
    return len(doc.pages), pos


def chapter_pages(pos, ci, total, nch):
    start = pos[f'ksc{ci}'][0]
    end = pos[f'ksc{ci + 1}'][0] if ci < nch else total
    return end - start


def splits(n, pos, ci, top):
    """잘린 꼭지 {번호: 시작 y 비율}. 끝 표지가 다음 쪽 맨 위에 걸리면(꼭지가 앞 쪽에서 딱 끝남) 잘린 걸로 안 센다."""
    out = {}
    for k in range(1, n + 1):
        s, e = pos.get(f'ksh{ci}_{k}'), pos.get(f'kse{ci}_{k}')
        if not s or not e:
            continue
        ep = e[0] - (1 if e[1] <= top + 1 else 0)
        if ep > s[0]:
            r = s[1] / s[2]
            # 짧게 걸림: 쪽 바닥(START_MIN 아래)에서 시작했거나, 시작 쪽에 제목 + SHORT_LINES 줄 이하만 걸렸다
            if SHORT_LINES and r < START_MIN and pos[f'_last{s[0]}'] - s[1] <= TITLE_PX + SHORT_LINES * 28.8:
                r = START_MIN
            out[k] = r
    return out


def push(ch, ci, k):
    return ch.replace(f'<h2 data-k="{ci}_{k}"', f'<h2 data-k="{ci}_{k}"{PUSH}', 1)


def run(path):
    h = open(path, encoding='utf-8').read()
    head, body = h.split('<body', 1)
    btag, body = body.split('>', 1)
    body, tail = body.rsplit('</body>', 1)
    parts = SEP.split(body)   # [장, 구분, 장, 구분, ...]
    nch = (len(parts) + 1) // 2
    chs, ns = {}, {}
    for ci in range(1, nch + 1):
        chs[ci], ns[ci] = mark(parts[(ci - 1) * 2], ci)

    def build(trials):
        for ci in range(1, nch + 1):
            parts[(ci - 1) * 2] = push(chs[ci], ci, trials[ci]) if ci in trials else chs[ci]
        return head + '<body' + btag + '>' + ''.join(parts) + '</body>' + tail

    total, pos = layout(build({}))
    top = min(pos[f'ksc{ci}'][1] for ci in range(1, nch + 1))
    base = {ci: (chapter_pages(pos, ci, total, nch), splits(ns[ci], pos, ci, top), pos) for ci in chs}
    tried = {ci: set() for ci in chs}
    report, rnd = [], 0
    while True:
        trials = {}
        for ci, (_, sp, _) in base.items():
            cands = sorted((r, k) for k, r in sp.items() if r >= START_MIN and k not in tried[ci] and f'{ci}:{k}' not in NOPUSH)
            if cands:
                # 가장 아래에 걸린 꼭지부터. SHORT_LINES 를 쓰면 장 앞 꼭지부터 — 뒤 회차에 앞 꼭지를 내리면 먼저 내린 뒤 꼭지가 낡아 쪽이 통째 빈다(계시록 2026-12-05 32·46쪽)
                trials[ci] = min(k for _, k in cands) if (SHORT_LINES or ci in FORCE) else cands[-1][1]
        if not trials:
            break
        rnd += 1
        total, pos = layout(build(trials))
        for ci, k in trials.items():
            tried[ci].add(k)
            pg0, sp0, pos0 = base[ci]
            pg, sp = chapter_pages(pos, ci, total, nch), splits(ns[ci], pos, ci, top)
            short0 = sum(r >= START_MIN for r in sp0.values()); short = sum(r >= START_MIN for r in sp.values())
            if short < short0 or (ci in FORCE and sp.get(k, 0) < START_MIN):   # 쪽 바닥에 짧게 걸린 꼭지 수가 줄면 장 쪽수가 늘어도 내린다(2026-12-04 사용자 B안). 쪽 중간에서 시작해 넘어가는 꼭지는 그대로 둔다
                title = re.sub(r'<[^>]+>', '', re.search(rf'<h2 data-k="{ci}_{k}"[^>]*>(.*?)</h2>', chs[ci], re.S).group(1)).strip()
                chpage = pos0[f'ksh{ci}_{k}'][0] - pos0[f'ksc{ci}'][0] + 1
                report.append((ci, title, chpage, short0, short, pg - pg0))
                chs[ci] = push(chs[ci], ci, k)
                base[ci] = (pg, sp, pos)
            else:
                title = re.sub(r'<[^>]+>', '', re.search(rf'<h2 data-k="{ci}_{k}"[^>]*>(.*?)</h2>', chs[ci], re.S).group(1)).strip()
                chpage = pos0[f'ksh{ci}_{k}'][0] - pos0[f'ksc{ci}'][0] + 1
                why = f'장 쪽수 {pg0}→{pg}' if pg > pg0 else f'아래 걸린 꼭지 {short0}→{short}'
                print(f'꼭지 보류: 제{ci}장 「{title[:28]}」(장 {chpage}쪽째, 시작 {sp0[k]:.2f}) {why}')
        print(f'  {rnd}회차: 시험 {len(trials)}장', flush=True)
    open(path, 'w', encoding='utf-8').write(build({}))
    for ci, t, pg, a, b, g in report:
        print(f'꼭지 내림: 제{ci}장 「{t[:28]}」(장 {pg}쪽째) 아래 걸린 꼭지 {a}→{b}' + (f', 장 +{g}쪽' if g else ''))
    print('꼭지 내림', len(report), '곳')


if __name__ == '__main__':
    if len(sys.argv) > 2:   # book.conf BW_KEEP_SECTION 이 "1" 이 아닌 숫자면 SHORT_LINES
        SHORT_LINES = int(sys.argv[2])
    run(sys.argv[1])
