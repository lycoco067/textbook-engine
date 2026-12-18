# (ref_figure-design/drafts/scripts/fit.py 에서 그대로 가져옴)
# 글상자 채우기 — 원고 블록을 순서대로 상자마다 들어가는 만큼 붓고, 넘치는 문단은 어절에서 잘라 다음 상자로 넘긴다.
# 글자는 바꾸지 않는다(자른 자리에서 태그만 닫았다가 다음 상자에서 다시 연다).
# weasyprint 가 있는 venv 파이썬으로 돈다:  .venv/bin/python fit.py job.json out.json
import json, re, sys
from weasyprint import HTML

job = json.load(open(sys.argv[1]))
HEAD = job['head']
TOK = re.compile(r'(<[^>]+>|\s+)')
SPLITTABLE = ('<p',)          # 성경 인용 블록은 쪼개지 않는다(교재 규칙: 인용은 한 덩어리)

def fits(box, items):
    html = (HEAD + f'<style>@page {{ size: {box["w"]}mm {box["h"]}mm; margin: 0; }}</style></head><body>'
            f'<div class="{box.get("cls", "")}" style="width:{box["w"]}mm">{box.get("pre", "")}{"".join(items)}</div></body></html>')
    return len(HTML(string=html, base_url='/').render().pages) == 1

def split(block, k):
    """block 을 k번째 어절 뒤에서 둘로 가른다."""
    toks = [t for t in TOK.split(block) if t != '']
    stack, words, cut = [], 0, None
    for i, t in enumerate(toks):
        if t.startswith('<'):
            if t.startswith('</'):
                stack.pop()
            elif not t.endswith('/>') and not re.match(r'<(br|img|hr)\b', t):
                stack.append(t)
        elif not t.isspace():
            words += 1
        elif words >= k and stack:
            cut = i; break
    if cut is None:
        return None
    head = ''.join(toks[:cut]) + ''.join(f'</{re.match(r"<(\w+)", t).group(1)}>' for t in reversed(stack))
    tail = ''.join(stack) + ''.join(toks[cut + 1:])
    i = head.rfind('<p>')                      # 잘린 문단만 끝줄도 양끝 맞춤(다음 상자로 이어지는 줄)
    if i >= 0:
        head = head[:i] + '<p class="cut">' + head[i + 3:]
    tail = re.sub(r'<(p|blockquote)>', r'<\1 class="cont">', tail, count=2)
    return head, tail

def nwords(block):
    return sum(1 for t in TOK.split(block) if t and not t.startswith('<') and not t.isspace())

stream = list(job['stream'])
out = []
for box in job['boxes']:
    items = []
    while stream:
        b = stream[0]
        if fits(box, items + [b]):
            items.append(b); stream.pop(0); continue
        if b.lstrip().startswith(SPLITTABLE):
            lo, hi, best = 1, nwords(b) - 1, None
            while lo <= hi:
                mid = (lo + hi) // 2
                s = split(b, mid)
                if s and fits(box, items + [s[0]]):
                    best, lo = s, mid + 1
                else:
                    hi = mid - 1
            if best and nwords(best[0]) >= 4:
                items.append(best[0]); stream[0] = best[1]
        break
    # 소제목이 상자 끝에 혼자 남지 않게
    if stream and len(items) > 1 and re.match(r'\s*<h[12]', items[-1]):
        stream.insert(0, items.pop())
    out.append(''.join(items))
used = []
if job.get('measure'):
    for box, c in zip(job['boxes'], out):
        lo, hi = 0.0, box['h']
        for _ in range(9):
            mid = (lo + hi) / 2
            if fits(dict(box, h=mid), [c]): hi = mid
            else: lo = mid
        used.append(hi)
json.dump({'boxes': out, 'rest': stream, 'used': used}, open(sys.argv[2], 'w'), ensure_ascii=False)
