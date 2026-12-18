#!/usr/bin/env python3
"""손교정 넣은 말: 판독 JSON(before→after)에서 저자가 넣거나 바꾼 말만 뽑고, 원고에 남았는지 본다.

사용법:
  handcorr_inserted.py <책 폴더>           장별 `_edit/handcorr_protect/NN_넣은말.md`를 쓴다
  handcorr_inserted.py <책 폴더> --check   넣은 말이 chapters/NN_*.md에 남았는지 본다(⚠️ 자리만 출력)
- 판독 JSON: `<책>/교정_비교/parts/chunk_*.json` (항목 키 before·after, 장은 "3강"·"3장" 꼴)
- 지킬 범위는 rules/16_handwritten-edits-scope.md. 넣은 말의 낱말과 뜻만 지키고 나머지는 교정 룰대로 고친다.
- --check는 조사·어미를 떼고 낱말 줄기로 찾는다. ⚠️는 사람이 그 자리를 본다(종료 코드 1).
"""
import difflib
import glob
import json
import os
import re
import sys

ENDS = sorted("다 이다 입니다 합니다 했다 한다 된다 됩니다 이에요 예요 이며 이고 이니 이라 라고 이 가 을 를 은 는 의 에 에서 에게 로 으로 도 만 와 과 이나 나 까지 부터 이야 야 요 고 며 서 면".split(), key=len, reverse=True)


def collect(book):
    by = {}
    for f in sorted(glob.glob(os.path.join(book, '교정_비교/parts/chunk_*.json'))):
        for p in json.load(open(f)):
            n = int(re.sub(r'\D', '', p['chapter']) or 0)
            if not n: continue   # 맺음말처럼 장 번호가 없는 쪽
            for it in p.get('items', []):
                bw, aw = it.get('before', '').split(), it.get('after', '').split()
                ins, dels = [], []
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bw, aw, autojunk=False).get_opcodes():
                    if op in ('insert', 'replace'):
                        ins.append(' '.join(aw[j1:j2]))
                    if op in ('delete', 'replace'):
                        dels.append(' '.join(bw[i1:i2]))
                if ins or dels:
                    by.setdefault(n, []).append((p['page'], ins, dels, it.get('after', '')))
    return by


def stem(w):
    w = re.sub(r'\([^)]*\)?', '', w)  # 괄호 성구·원어
    w = re.sub(r'[^가-힣0-9]', '', w)
    if re.search(r'(다|요|자)$', w):  # 서술어는 어미가 바뀌어도 되므로 앞 줄기만 본다
        return w[:-2] if len(w) - 2 >= 2 else ''
    for e in ENDS:
        if w.endswith(e) and len(w) - len(e) >= 2:
            return w[: -len(e)]
    return w


def write(book, by):
    out = os.path.join(book, '_edit', 'handcorr_protect')
    os.makedirs(out, exist_ok=True)
    for n, rows in sorted(by.items()):
        with open(os.path.join(out, f'{n:02d}_넣은말.md'), 'w') as w:
            w.write(f'# {n}장 저자 손교정: 저자가 넣거나 바꾼 말 ({len(rows)}곳)\n\n')
            w.write('지킬 것은 「넣은 말」의 낱말과 뜻이다(rules/16_handwritten-edits-scope.md). 문장 나누기·어순·연결어·어미·책 용어는 교정 룰대로 고친다. 「뺀 말」은 다시 넣지 않는다. 「교정 후」는 자리 찾기용 판독본이다.\n\n')
            for page, ins, dels, a in rows:
                w.write(f'- [{page}쪽] 넣은 말: {" / ".join(ins) or "-"} | 뺀 말: {" / ".join(dels) or "-"}\n  - 교정 후: {a}\n')
        print(f'{n:02d}장 {len(rows)}곳')


def check(book, by):
    bad = 0
    for n, rows in sorted(by.items()):
        hit = glob.glob(os.path.join(book, 'chapters', f'{n:02d}_*.md'))
        if not hit:
            continue
        text = re.sub(r'[^가-힣0-9]', '', re.sub(r'<[^>]+>', '', open(hit[0]).read()))
        for page, ins, _, _ in rows:
            for chunk in ins:
                miss = [w for w in chunk.split() if len(stem(w)) >= 2 and stem(w) not in text]
                if miss:
                    bad += 1
                    print(f'⚠️ {n:02d}장 [{page}쪽] 넣은 말 「{chunk}」 못 찾음: {" ".join(miss)}')
    print(f'⚠️ {bad}곳' if bad else '✅ 넣은 말 전부 남음')
    return bad


if __name__ == '__main__':
    book = sys.argv[1]
    by = collect(book)
    if '--check' in sys.argv:
        sys.exit(1 if check(book, by) else 0)
    write(book, by)
