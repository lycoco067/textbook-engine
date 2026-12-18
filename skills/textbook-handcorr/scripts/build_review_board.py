"""손교정 보드 두 개를 한 번에 만들고 같이 연다.

사용: python3 -I build_review_board.py <책 폴더(claudedocs/<책>)> [--port 8010] [--no-open] [--keep-resolved] [--stats] [--cache DIR]
  검토 보드  : <책>/교정_비교/_loc_검토/<책>_검토보드.html  (사진 | 교정 후, 헷갈리는 항목만, 심각 라벨 하나)
  통합 보드  : <책>/교정_비교/<책>_손교정_통합.html          (사진 | 교정 전 | 교정 후, 전 항목, 장별 이동 링크)
입력: <책>/교정_비교/parts/chunk_*.json (판독 결과), <책>/교정/ (사진), <책>/chapters/ (원고)
선택: <책>/교정_비교/review_extra.json = {"<사진번호>#<쪽 안 항목 번호(1부터)>": {"ask": "결정이 필요한 질문"}}
  ask 가 달린 항목은 헷갈림이 아니어도 검토 보드에 올라가고 빨간 [결정]으로 표시된다. 답이 나오면 그 항목을 지운다.
--stats 는 보드를 만들지 않고 선별 결과(항목 수·심각 사유별 수·심각 목록)만 출력한다.
기존 스크립트(handcorr/engine/handcorr_locate.py, handcorr_board_html.py)를 경로로 불러 쓴다. 복사하지 않는다.
"""
import argparse
import collections
import difflib
import glob
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TE = os.path.normpath(os.path.join(HERE, '..', 'engine'))

# ---------------------------------------------------------------- 선별 기준
# 헷갈림 = 판독 에이전트의 q 메모에 "불확실·갈림·추정" 같은 말이 있는 항목. 손글씨를 어떻게 읽었는지 근거만 적은 q 는 해당 없다.
UNSURE = re.compile(
    r'불확실|불명|갈림|갈려|추정|로도 (보|읽)|처럼 보|같아 보|확정 못|안 보|판독 불가|애매|알 수 없|\?|일 수도|일지도|가능성'
    r'|확신|도 보임|처럼도|로도 보|불분명|모호|판독이 어려|읽기 어렵|어색|끊김|임의|미반영|반영 안|반영하지|못 넣')
# 저자가 사진을 보고 확정해 준 항목(q 끝에 "저자 확인(날짜): ..." 도장)은 더는 헷갈림이 아니다.
RESOLVED = re.compile(r'저자 확인\(\d{4}-\d{2}-\d{2}\)')
VERSE = re.compile(r'([1-3]?[가-힣]{1,4})\s?(\d{1,3})[:：](\d{1,3})(?:[~\-](\d{1,3}))?')
# 심각 = 뜻이 깨졌거나 원고에 못 넣은 것. 사유는 한 줄로 보드에 적는다. 위에서부터 맞는 사유를 최대 2개 쓴다.
SEVERE = [
    ('글자를 못 읽음', re.compile(r'판독 불가|읽을 수 없|알아볼 수 없|못 읽|판독이 어려|읽기 어렵')),
    ('원고에 못 넣음', re.compile(r'반영 안|반영하지|미반영|못 넣|넣지 못|after에 넣지 않|[라서고해] (?:뺌|제외)|뺐')),
    ('문장이 안 이어짐', re.compile(r'의미 불명|뜻이 안|비문|서술어가 없|문장이 (끊|안)|끊김|이어지지 않|말이 안|문장 전체|확인 필요')),
    ('뜻이 달라질 수 있음', re.compile(r'뜻이 달라|의미가 달라|뜻이 바뀌|반대로 (읽|보)')),
]
CLAUSE = re.compile(r'[;|]|(?<=[.)])\s+')


QUOTED = re.compile(r"'([^']{1,40})'")
POS = re.compile(r'글자|위치|자리|연결|들어가|이어지|삽입|뒤에|앞에')   # 불확실한 것이 숫자가 아니라 위치·글자일 때


def numeric(t):
    """따옴표 안 낱말이 성구 주소·숫자 자체인가('창 1:28', '1월 14일', '666'). '이스라엘의 12지파'처럼 낱말이 섞이면 아니다."""
    rest = re.sub(r'[\d\s,.:：~\-–()\[\]월일절장년호번째명개]', '', t)
    return bool(re.search(r'\d', t)) and len(rest) <= 2


def verse_gap(q, after):
    """불확실하다는 말 바로 앞에 인용된 낱말이 성구 장절·숫자면 사유를 돌려준다.
    ('창 1:28' 판독 불확실 / '1월 1일'은 '1월 11일'일 수도 → 해당. 숫자가 위치 단서로만 나온 경우는 해당 없음.)"""
    books = {m.group(1) for m in VERSE.finditer(after)}
    why = '성구 장절·숫자가 갈림'
    for c in CLAUSE.split(q):
        ms = list(UNSURE.finditer(c))
        if not ms:
            continue
        if re.search(r'숫자|장절', c):
            return why
        for m in ms:
            near = list(QUOTED.finditer(c[:m.start()]))
            if near and m.start() - near[-1].end() <= 30 and not POS.search(c[near[-1].end():m.start()]):
                t = near[-1].group(1)
                if numeric(t) or t in books:
                    return why
    return None


def severe(it):
    q = it.get('q', '')
    why = [name for name, rx in SEVERE if rx.search(q)]
    g = verse_gap(q, it['after'])
    if g:
        why.append(g)
    return ' · '.join(why[:2]) or None


# ---------------------------------------------------------------- 원고에 들어간 모습
def toks(s):
    return re.findall(r'\s+|[^\s]+', s)


def inserted(before, after):
    A, B = toks(before), toks(after)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op in ('insert', 'replace'):
            s = ''.join(B[j1:j2]).strip()
            if len(s.replace('**', '')) >= 3:
                out.append(s)
    return sorted(out, key=len, reverse=True)[:3]


def chapter_texts(book):
    cache = {}

    def get(chapter):
        m = re.match(r'(\d+)', chapter or '')
        if not m:
            return []
        n = int(m.group(1))
        if n not in cache:
            fs = sorted(glob.glob(os.path.join(book, 'chapters', f'{n:02d}_*.md')))
            cache[n] = [re.sub(r'\s+', ' ', open(f).read()) for f in fs]
        return cache[n]
    return get


def applied(it, chapter, get):
    if it.get('mark') == '박스':   # 말씀 박스는 문장 안이 아니라 `> 본문 — 계 2:20~21` 로 들어간다
        for m in VERSE.finditer(it['after']):
            for t in get(chapter):
                k = t.find('— ' + m.group(0))
                if k >= 0:
                    return {'text': t[max(0, k - 60):k + len(m.group(0)) + 38], 'frag': '— ' + m.group(0)}
    for frag in inserted(it['before'], it['after']):
        f = re.sub(r'\s+', ' ', frag)
        for t in get(chapter):
            for tt, ff in ((t, f), (t.replace('**', ''), f.replace('**', ''))):
                k = tt.find(ff)
                if k >= 0:
                    return {'text': tt[max(0, k - 60):k + len(ff) + 36], 'frag': ff}
    return None


# ---------------------------------------------------------------- 서버·열기
def http_ok(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def port_free(port):
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', port)) != 0


def serve(book, port, probe_rel):
    """book 폴더가 루트인 http 서버 주소를 돌려준다. 이미 떠 있으면 재사용, 다른 폴더가 잡고 있으면 다음 포트."""
    for p in range(port, port + 10):
        base = f'http://127.0.0.1:{p}/'
        if http_ok(base + urllib.parse.quote(probe_rel)):
            return base
        if port_free(p):
            subprocess.Popen([sys.executable, '-m', 'http.server', str(p), '--bind', '127.0.0.1'], cwd=book,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            for _ in range(20):
                time.sleep(0.25)
                if http_ok(base + urllib.parse.quote(probe_rel)):
                    return base
    raise SystemExit('서버를 못 띄움: 포트 %d~%d' % (port, port + 9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('book')
    ap.add_argument('--port', type=int, default=8010)
    ap.add_argument('--no-open', action='store_true')
    ap.add_argument('--keep-resolved', action='store_true', help='저자 확인 도장이 찍힌 항목도 검토 보드에 올린다')
    ap.add_argument('--stats', action='store_true')
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/handcorr_ocr'))
    a = ap.parse_args()

    book = os.path.abspath(a.book)
    name = os.path.basename(book)
    cmp_dir = os.path.join(book, '교정_비교')
    photos = os.path.join(book, '교정')
    out = os.path.join(cmp_dir, '_loc_검토')
    review_html = os.path.join(out, f'{name}_검토보드.html')
    all_html = os.path.join(cmp_dir, f'{name}_손교정_통합.html')
    parts_glob = os.path.join(cmp_dir, 'parts', 'chunk_*.json')
    for p in (photos, os.path.join(cmp_dir, 'parts')):
        if not os.path.isdir(p):
            raise SystemExit(f'없음: {p}')

    pages = [x for f in sorted(glob.glob(parts_glob)) for x in json.load(open(f))]
    pages.sort(key=lambda x: (x.get('page') or 9999, x.get('no', '')))
    extra_path = os.path.join(cmp_dir, 'review_extra.json')
    extra = json.load(open(extra_path)) if os.path.exists(extra_path) else {}
    get = chapter_texts(book)

    # 1) 검토 보드에 올릴 항목 고르기
    sel_pages = []
    n_total = n_unsure = n_resolved = n_sev = n_ask = n_noapplied = 0
    reasons = collections.Counter()
    sev_list = []
    for pg in pages:
        its = []
        for k, it in enumerate(pg['items'], 1):
            n_total += 1
            q = it.get('q', '')
            ask = (extra.get(f'{pg["no"]}#{k}') or {}).get('ask')
            unsure = bool(q) and bool(UNSURE.search(q))
            done = bool(RESOLVED.search(q))
            if unsure and done and not a.keep_resolved:
                n_resolved += 1
                unsure = False
            if not (unsure or ask):
                continue
            n_unsure += unsure
            it2 = {x: it[x] for x in ('before', 'after') if x in it}
            if unsure:
                it2['q'] = q
                why = severe(it)
                if why:
                    it2['sev'] = why
                    n_sev += 1
                    for w in why.split(' · '):
                        reasons[w] += 1
                    sev_list.append((pg['no'], pg['chapter'], k, why, q[:90]))
            if ask:
                it2['ask'] = ask
                n_ask += 1
            notes = []
            if it.get('mark'):   # 박스·괄호는 라벨을 달지 않고 점검 메모로 구분한다
                notes.append(f'{it["mark"]} 표시')
            ap_ = applied(it, pg['chapter'], get)
            if ap_:
                it2['applied'] = ap_
            else:
                n_noapplied += 1
                notes.append('원고에서 못 찾음')   # 점검 메모(헷갈림으로 세지 않는다). 삽입문 어미를 존댓말로 맞춘 경우도 여기에 든다
            if notes:
                it2['note'] = ' · '.join(notes)
            its.append(it2)
        if its:
            sel_pages.append({**{x: pg[x] for x in ('no', 'photo', 'page', 'chapter')}, 'items': its})
    n_items = sum(len(p['items']) for p in sel_pages)
    print(f'전체 {len(pages)}장 {n_total}항목 -> 검토 {len(sel_pages)}곳 {n_items}항목 (헷갈림 {n_unsure} · 결정 {n_ask} · 심각 {n_sev} · '
          f'저자 확인으로 뺀 것 {n_resolved} · 원고에서 못 찾은 것 {n_noapplied})')
    print('심각 사유:', dict(reasons))
    if a.stats:
        for s in sev_list:
            print(*s, sep=' | ')
        return

    # 2) 사진 위 화살표(위치 잡기)
    os.makedirs(out, exist_ok=True)
    pj = os.path.join(out, 'pages.json')
    json.dump(sel_pages, open(pj, 'w'), ensure_ascii=False)
    r = subprocess.run([sys.executable, '-I', os.path.join(TE, 'handcorr_locate.py'), pj, photos, out, a.cache],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-800:])
    print(r.stdout.strip())
    located = json.load(open(os.path.join(out, 'located.json')))
    n_noloc = sum(1 for p in located for i in p['items'] if not i.get('loc'))

    # 3) 검토 보드
    head = (f'<b>검토 {len(located)}곳 · 항목 {n_items} · 심각 {n_sev}'
            + (f' · 결정 {n_ask}' if n_ask else '') + (f' · 위치 못 찾음 {n_noloc}' if n_noloc else '')
            + ' · 사진 | 교정 후 · 빨간 화살표 = 사진 속 위치 · 회색 줄 = 원고에 들어간 모습</b>')
    run = lambda *argv: subprocess.run([sys.executable, '-I', os.path.join(TE, 'handcorr_board_html.py'), *argv],
                                       check=True, capture_output=True, text=True)
    run(os.path.join(out, 'located.json'), photos, review_html, f'{name} 검토', '--no-before', '--big-after',
        f'--head={head}', f'--title={name} 검토 보드', f'--of={len(pages)}')
    # 4) 3칸 통합 보드(전 항목, 최신 parts 기준)
    run(parts_glob, photos, all_html, name, f'--title={name} 손교정 통합')

    # 5) 서버 확인 후 같이 열기
    rel1 = os.path.relpath(review_html, book)
    rel2 = os.path.relpath(all_html, book)
    base = serve(book, a.port, rel2)
    urls = [base + urllib.parse.quote(rel1), base + urllib.parse.quote(rel2)]
    for u in urls:
        if not http_ok(u):
            raise SystemExit(f'200 아님: {u}')
    print('검토 보드:', base + rel1)
    print('3칸 통합 :', base + rel2)
    if not a.no_open:
        subprocess.run(['open', *urls], check=True)


if __name__ == '__main__':
    main()
