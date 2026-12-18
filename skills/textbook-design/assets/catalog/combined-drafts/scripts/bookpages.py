# 지금 교재 PDF(흑백고딕 통합본)에서 쪽마다 글과 쪽 번호를 뽑아, 원고 위치 → 실제 쪽 번호를 찾는다.
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, OUT
PDF = os.environ.get('BOOK_PDF', ROOT + '/_흑백고딕/' + os.path.basename(ROOT) + '_교재_흑백고딕_통합.pdf')   # 환경변수 BOOK_PDF
CACHE = OUT + '/scripts/_bookpages.json'
norm = lambda s: re.sub(r'[\s​“”"\'·.,?!()]', '', re.sub(r'<[^>]+>', '', s))
def load():
    if os.path.exists(CACHE) and os.path.getmtime(CACHE) > os.path.getmtime(PDF):
        return json.load(open(CACHE))
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', PDF], capture_output=True, text=True).stdout).group(1))
    pages = []
    for i in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), PDF, '-'], capture_output=True, text=True).stdout
        lines = [l.strip() for l in t.splitlines() if l.strip()]
        folio = i - 6 if i > 6 else None   # 본문 1쪽 = PDF 7쪽(앞부속 6쪽), 끝까지 같은 차이
        pages.append(dict(pdf=i, folio=folio, text=norm(t)))
    json.dump(pages, open(CACHE, 'w'), ensure_ascii=False)
    return pages
PAGES = None
def folio_of(html_block, after_pdf=0):
    """블록 앞부분 글이 처음 나오는 쪽의 (pdf쪽, 쪽 번호)."""
    global PAGES
    PAGES = PAGES or load()
    key = norm(html_block)[:24]
    for p in PAGES:
        if p['pdf'] > after_pdf and key and key in p['text']:
            return p['pdf'], p['folio']
    # 쪽을 넘어가며 잘린 경우 — 앞 12자만
    for p in PAGES:
        if p['pdf'] > after_pdf and norm(html_block)[:12] in p['text']:
            return p['pdf'], p['folio']
    return None, None
def part_page(no):
    """부 간지 쪽(pdf) — 'N부' 제목만 있는 짧은 쪽."""
    global PAGES
    PAGES = PAGES or load()
    for p in PAGES:
        if p['text'].startswith(no) and len(p['text']) < 200 and p['pdf'] > 8:
            return p['pdf'], p['folio']
    return None, None
if __name__ == '__main__':
    import sys
    from common import Ch, parts
    for pt in parts(): print(pt['no'], part_page(pt['no']))
    for n in (1, 2, 14, 26, 40, 47):
        c = Ch(n); print(n, folio_of(c.body[0]))
