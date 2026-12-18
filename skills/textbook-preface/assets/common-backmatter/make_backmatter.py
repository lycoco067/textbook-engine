# 흑백·고딕 교재 여러 권 공통 뒷부속 — 부록(출처 색인)·찾아보기·용어 해설·참고문헌·맺음말.
# 새 글은 짓지 않는다. 쪽수·구절·정의 문장은 전부 각 권의 흑백 본문 PDF와 원고에서 뽑는다.
# 쪽수는 흑백본(_흑백고딕/*_본문_흑백고딕.pdf) 기준이다 — 본문 PDF 의 n번째 면 = 찍힌 쪽번호 n.
# 사용: python3 make_backmatter.py <설정.json>   (또는 BACKMATTER_CONF=<설정.json>)  → 이 폴더에 5개 PDF
# 설정 JSON 견본(경로는 실행 위치 기준):
#   {"books": [{"abbr": "가", "name": "책A", "pdf": "books/책A/_흑백고딕/책A_본문_흑백고딕.pdf",
#               "chapters": "books/책A/chapters/[0-2][0-9]_*.md", "exclude": ""}],
#    "glossary": "books/책A/glossary.md", "lecturer": "{{저자}}", "channel": "{{채널}}",
#    "closing_quote": ["{{뒷장 인용 첫 줄}}", "{{뒷장 인용 둘째 줄}}"], "closing_source": "{{인용 출처}}",
#    "publisher": "{{출판사}}", "stop": []}
import glob, html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WEASY = 'weasyprint'
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../textbook-render/scripts/bw')))
from make_book import BIBLE, REF  # 성경 약어·장절 정규식은 흑백 빌드와 한 벌로 쓴다

CONF_PATH = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('BACKMATTER_CONF', '')
if not CONF_PATH or not os.path.exists(CONF_PATH):
    sys.exit('설정 JSON이 필요하다. 사용: python3 make_backmatter.py <설정.json> (파일 머리 주석의 견본 참고)')
CONF = json.load(open(CONF_PATH, encoding='utf-8'))


def _chapters(b):
    ch = b['chapters']
    files = sorted(glob.glob(ch)) if isinstance(ch, str) else list(ch)
    return [f for f in files if not (b.get('exclude') and b['exclude'] in f)]


BOOKS = [(b['abbr'], b['name'], b['pdf'], _chapters(b)) for b in CONF['books']]  # (약칭, 책, 본문 PDF, 원고)
ORDER = BIBLE.split('|')

CSS = """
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
.pg { color: #000; }
.def { margin: 0 0 .8em; break-inside: avoid; }
.def b { font-weight: 900; font-size: 10.5pt; }
.def .src { font-size: 7.8pt; color: #444; }
.ref { margin: 0 0 .6em; }
.close { height: 23cm; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
.close .q { font-size: 15pt; font-weight: 700; line-height: 1.9; }
.close .s { font-size: 10pt; margin-top: 1em; }
.close .rule { width: 30%; border-top: 1px solid #000; margin: 2.2em 0 1.2em; }
.close .i { font-size: 16pt; font-weight: 900; letter-spacing: .12em; }
"""


def page_texts(pdf):
    t = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True, check=True).stdout
    return [re.sub(r'\s+', ' ', p) for p in t.split('\f')]


def ranges(nums):
    """[3,4,5,9] → '3–5, 9'"""
    nums, out, i = sorted(set(nums)), [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f'{nums[i]}–{nums[j]}')
        i = j + 1
    return ', '.join(out)


def where(hits):
    """{'계': [..], '종': [..]} → '계 3–5 · 종 12'"""
    return ' · '.join(f'{k} {ranges(v)}' for k, _, _, _ in BOOKS if (v := hits.get(k)))


def page(title_en, title, body, note=''):
    return (f"<!DOCTYPE html><html lang='ko'><head><meta charset='UTF-8'><style>{CSS}</style></head><body>"
            f"<div class='head-en'>{title_en}</div><h1>{title}</h1><div class='headrule'></div>"
            + (f"<div class='note'>{note}</div>" if note else '') + body + '</body></html>')


def render(name, doc):
    src = f'{HERE}/{name}.html'
    open(src, 'w', encoding='utf-8').write(doc)
    subprocess.run([WEASY, '-e', 'utf-8', src, f'{HERE}/{name}.pdf'], check=True, capture_output=True)
    os.remove(src)
    print('OK →', f'{name}.pdf')


TEXTS = {k: page_texts(pdf) for k, _, pdf, _ in BOOKS}
LEGEND = '쪽수는 흑백본 기준 — ' + ' · '.join(f'{k} = {name}' for k, name, _, _ in BOOKS) + '.'


# ── 1) 부록 — 성구 색인 ─────────────────────────────
def verse_index():
    idx = {}
    for k, *_ in BOOKS:
        for n, t in enumerate(TEXTS[k], 1):
            for m in REF.finditer(t):
                ref = re.sub(r'\s+', '', m.group(1))
                bm = re.match(r'(' + BIBLE + r')(\d+)(?::(\d+))?', ref)
                if not bm or ':' not in ref:  # 장만 가리킨 것(계 12장)은 뺀다 — 구절 색인이다
                    continue
                key = f'{bm.group(1)} {ref[len(bm.group(1)):]}'
                idx.setdefault(key, {}).setdefault(k, []).append(n)

    def sort_key(key):
        b, rest = key.split(' ', 1)
        nums = [int(x) for x in re.findall(r'\d+', rest)[:2]] + [0, 0]
        return (ORDER.index(b), nums[0], nums[1], rest)

    body, cur = "<div class='cols'>", None
    for key in sorted(idx, key=sort_key):
        b = key.split(' ')[0]
        if b != cur:
            body += f'<h2>{b}</h2>'; cur = b
        body += f"<div class='e'><b>{html.escape(key)}</b>&ensp;<span class='pg'>{where(idx[key])}</span></div>"
    render('01_부록_성구색인', page('APPENDIX', '부록 — 성구 색인', body + '</div>',
                                 f'{len(BOOKS)}권 본문에 장·절로 인용된 성경 구절 {len(idx)}곳. ' + LEGEND))


# ── 2) 찾아보기 / 3) 용어 해설 — 용어는 표기 통일 용어집(설정 glossary 의 정타 열)에서 ──
def terms():
    g = open(CONF['glossary'], encoding='utf-8').read().split('## 🔒 정타 강제의 범위')[0]
    out = set()
    for line in g.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.startswith('|') or len(cells) < 2 or set(cells[1]) <= set('-: '):
            continue
        for part in re.split(r'\s*/\s*', cells[-1]):
            t = re.split(r'\s*[(（—=→:·]', part)[0].strip(' *`"\'')
            # 숫자만 있는 말은 666·777·144,000 처럼 세 자리 이상만 (10·14 는 쪽번호·장절과 구분이 안 된다)
            if re.fullmatch(r'[0-9,]+', t) and len(t.replace(',', '')) < 3:
                continue
            if re.fullmatch(r'(' + BIBLE + r')\s?\d+.*', t):  # '계 21' 같은 장절은 성구 색인 몫이다
                continue
            if 2 <= len(t) <= 12 and re.fullmatch(r'[가-힣0-9,\s]+', t) and t not in STOP:
                out.add(t)
    return sorted(out)


# 표기 통일용으로 용어집에 오른 일반어 — 색인 표제로는 뜻이 없다
STOP = {'정타', '표기', '첫째', '둘째', '셋째'} | set(CONF.get('stop', []))
TOO_MANY = 100  # 여러 권 합쳐 이보다 많은 쪽에 나오는 말(책의 중심어 등)은 쪽 나열이 쓸모없어 뺀다


def find_index(ts):
    idx = {}
    for t in ts:
        pat = re.compile(re.escape(t).replace(r'\ ', r'\s?'))
        hits = {k: [n for n, p in enumerate(TEXTS[k], 1) if pat.search(p)] for k, *_ in BOOKS}
        hits = {k: v for k, v in hits.items() if v}
        if hits and sum(map(len, hits.values())) <= TOO_MANY:
            idx[t] = hits
    return idx


def index_page(idx):
    body, cur = "<div class='cols'>", None
    cho = 'ㄱㄱㄴㄷㄷㄹㅁㅂㅂㅅㅅㅇㅈㅈㅊㅋㅌㅍㅎ'  # 초성 19개 → 된소리는 예사소리 칸에
    for t in sorted(idx):
        h = '숫자' if t[0].isdigit() else cho[(ord(t[0]) - 0xAC00) // 588]
        if h != cur:
            body += f'<h2>{h}</h2>'; cur = h
        body += f"<div class='e'><b>{html.escape(t)}</b>&ensp;<span class='pg'>{where(idx[t])}</span></div>"
    render('02_찾아보기', page('INDEX', '찾아보기', body + '</div>',
                            f'주요 용어 {len(idx)}개. 여러 권 합쳐 {TOO_MANY}쪽 넘게 나오는 말(책의 중심어 등)은 뺐다. ' + LEGEND))


def clean(s):
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'\*\*|__|`', '', s)
    return s.strip()


def glossary_page(idx):
    body, n = '', 0
    for t in sorted(idx):
        found = None
        for k, name, _, files in BOOKS:
            for f in files:
                chap = None
                for line in open(f, encoding='utf-8'):
                    hm = re.match(r'^# 제(\d+)(장|강)', line)
                    if hm:
                        chap = f'{hm.group(1)}{hm.group(2)}'
                    if line.startswith(('>', '#', '|', '!', '<', '-', '*', '```')):
                        continue
                    for s in re.split(r'(?<=다\.)\s+', clean(line)):
                        if (re.match(re.escape(t) + r'(\([^)]*\))?(이란|란|은|는)\s', s) and 15 <= len(s) <= 220
                                and (s.endswith('이다.') or re.search(r'뜻|가리킨다|말이다|말한다|곧 ', s))):
                            found = (s, f'{name} {chap}' if chap else name); break
                    if found: break
                if found: break
            if found: break
        if found:
            n += 1
            body += (f"<div class='def'><b>{html.escape(t)}</b><br>{html.escape(found[0])} "
                     f"<span class='src'>({found[1]})</span></div>")
    render('03_용어해설', page('GLOSSARY', '용어 해설', "<div class='cols'>" + body + '</div>',
                              f'용어 {n}개. 풀이는 새로 쓰지 않고 본문의 정의 문장을 그대로 옮겼다. 괄호 = 출처 장.'))


# ── 4) 참고문헌 — 사실만: 원 강의·성경 역본 ────────────
def references():
    cnt = {name: len(re.findall(r'^# 제\d+(?:장|강)', ''.join(open(f, encoding='utf-8').read() for f in files), re.M))
           for _, name, _, files in BOOKS}
    body = ("<h2>원 강의</h2>"
            + ''.join(f"<div class='ref'>{CONF['lecturer']}. 「{name}」 강의 {c}편. {CONF['channel']}(YouTube).</div>" for name, c in cnt.items())
            + "<h2>성경</h2><div class='ref'>본문 인용은 『개역한글판 성경』을 따랐다.</div>")
    render('04_참고문헌', page('REFERENCES', '참고문헌', body))


# ── 5) 맺음말 — 인용 + 출판사명 (설정 closing_quote·closing_source·publisher) ──
def closing():
    q = '<br>'.join(html.escape(x) for x in CONF['closing_quote'])
    body = (f"<div class='close'><div class='q'>“{q}”</div>"
            f"<div class='s'>{html.escape(CONF['closing_source'])}</div><div class='rule'></div>"
            f"<div class='i'>{html.escape(CONF['publisher'])}</div></div>")
    doc = page('', '', body).replace("<div class='head-en'></div><h1></h1><div class='headrule'></div>", '')
    render('05_맺음말', doc)


if __name__ == '__main__':
    verse_index()
    idx = find_index(terms())
    index_page(idx)
    glossary_page(idx)
    references()
    closing()
    # 한 권으로 — 부록 → 용어 해설 → 참고문헌 → 찾아보기 → 맺음말(마지막 면)
    subprocess.run(['pdfunite', *(f'{HERE}/{n}.pdf' for n in ('01_부록_성구색인', '03_용어해설', '04_참고문헌',
                                                             '02_찾아보기', '05_맺음말')), f'{HERE}/common-backmatter.pdf'], check=True)
    print('OK → common-backmatter.pdf')
