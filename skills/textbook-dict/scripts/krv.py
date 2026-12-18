#!/usr/bin/env python3
"""개역한글 본문 조회 (대한성서공회 bskorea, version=HAN). 캐시: $KRV_CACHE (기본 claudedocs/_krv_cache/)
사용: python3 krv.py 마 10 8        → 마 10:8
      python3 krv.py 신 29 1-4      → 범위
      python3 krv.py 신 29          → 장 전체
      python3 krv.py --grep 신 29 이름   → 그 장에서 낱말 검색
"""
import sys, os, re, html, urllib.request
CODES = dict(zip(
 "창 출 레 민 신 수 삿 룻 삼상 삼하 왕상 왕하 대상 대하 스 느 에 욥 시 잠 전 아 사 렘 애 겔 단 호 욜 암 옵 욘 미 나 합 습 학 슥 말 마 막 눅 요 행 롬 고전 고후 갈 엡 빌 골 살전 살후 딤전 딤후 딛 몬 히 약 벧전 벧후 요일 요이 요삼 유 계".split(),
 "gen exo lev num deu jos jdg rut 1sa 2sa 1ki 2ki 1ch 2ch ezr neh est job psa pro ecc sng isa jer lam ezk dan hos jol amo oba jnh mic nam hab zep hag zec mal mat mrk luk jhn act rom 1co 2co gal eph php col 1th 2th 1ti 2ti tit phm heb jas 1pe 2pe 1jn 2jn 3jn jud rev".split()))
CACHE = os.environ.get("KRV_CACHE", "claudedocs/_krv_cache")   # 장 단위 캐시 폴더
def chapter(bk, ch):
    code = CODES[bk]; p = os.path.join(CACHE, f"{code}_{ch}.txt")
    if os.path.exists(p): raw = open(p, encoding="utf-8").read()
    else:
        u = f"https://www.bskorea.or.kr/bible/korbibReadpage.php?version=HAN&book={code}&chap={ch}&sec=1"
        h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=20).read().decode("utf-8","ignore")
        i = h.index('id="tdBible1"'); j = h.find('var fontSize', i); body = h[i:j]
        body = re.sub(r"<div id='D_[^']*'.*?</div>", ' ', body, flags=re.S)
        body = re.sub(r'<font class="smallTitle">.*?</font>', ' ', body, flags=re.S)
        body = re.sub(r'<font class="chapNum">.*?</font>', ' ', body, flags=re.S)
        body = re.sub(r'<b>개역한글</b>', ' ', body)
        body = re.sub(r'<a class=comment.*?</a>', '', body, flags=re.S)
        body = re.sub(r'<span class="number">(\d+)(?:&nbsp;)*</span>', r'\n@@\1 ', body)
        t = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', ' ', body)))
        raw = re.sub(r'[ \t\xa0]+', ' ', t)
        os.makedirs(CACHE, exist_ok=True); open(p, "w", encoding="utf-8").write(raw)
    vs = {}
    for m in re.finditer(r'@@(\d+)\s+(.*?)(?=\n@@|\Z)', raw, re.S):
        vs[int(m.group(1))] = re.sub(r'\s+', ' ', m.group(2)).strip()
    return vs
def main(a):
    g = None
    if a[0] == "--grep": g = a[3]; a = a[1:3]
    bk, ch = a[0], int(a[1]); vs = chapter(bk, ch)
    if g:
        for n, t in vs.items():
            if g in t: print(f"{bk} {ch}:{n} {t}")
        return
    if len(a) > 2:
        r = a[2].replace("~", "-"); s, e = (r.split("-") + [r])[:2]; rng = range(int(s), int(e) + 1)
    else: rng = sorted(vs)
    for n in rng: print(f"{bk} {ch}:{n} {vs.get(n, '(없음)')}")
if __name__ == "__main__": main(sys.argv[1:])
