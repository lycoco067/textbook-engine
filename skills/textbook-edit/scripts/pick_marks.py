# 형광펜 후보: 요약 불릿과 바이그램이 닮은 본문 문장을 고른다. 사용: BOOK_ROOT=<책 폴더> python3 pick_marks.py → _edit/work/marks.json
import re,glob,os,sys,json
B=os.path.abspath(os.environ.get('BOOK_ROOT','.'))
def bg(s):
    s=re.sub(r'[^가-힣0-9A-Za-z]','',re.sub(r'\*\*','',s)); return {s[i:i+2] for i in range(len(s)-1)}
def safe_sents(t):
    out=[];start=0;depth=0
    for i,ch in enumerate(t):
        if ch in '“「(‘': depth+=1
        elif ch in '”」)’': depth=max(0,depth-1)
        if ch in '.?!' and depth==0 and (i+1==len(t) or t[i+1]==' '):
            out.append((start,i+1)); start=i+2
    return out
res={}
for f in sorted(glob.glob(B+'/chapters/*.md')):
    nn=os.path.basename(f)[:2]; txt=open(f,encoding='utf-8').read()
    body,_,summ=txt.partition('## 한눈에 보기')
    bullets=[re.sub(r'^\s*[-*]\s*','',l) for l in summ.split('\n') if re.match(r'^\s*[-*]\s',l)]
    lines=body.split('\n'); sec=0; cands=[]
    for li,l in enumerate(lines):
        if l.startswith('## '): sec+=1; continue
        s=l.strip()
        if sec==0 or not s or re.match(r'^(#|>|\||!\[|-|```|[a-z_]+:)',s): continue
        for a,b in safe_sents(l):
            st=l[a:b]
            if not (25<=len(st)<=110): continue
            if st.count('**')%2 or '"' in st or '“' in st or st.endswith('?'): continue
            if re.match(r'^(그런데|그러면|하지만|그래서|또|이것은|이는|그러니)',st): continue
            cands.append((li,a,b,sec,st,bg(st)))
    picks=[]; used=set(); usedsec=set()
    for bl in bullets:
        bb=bg(bl); best=None
        for c in cands:
            if (c[0],c[1]) in used or c[3] in usedsec: continue
            sc=len(bb&c[5])/max(1,len(bb|c[5]))
            if best is None or sc>best[0]: best=(sc,c)
        if best and best[0]>0.12:
            c=best[1]; picks.append((round(best[0],2),c[0],c[1],c[2],c[3],c[4])); used.add((c[0],c[1])); usedsec.add(c[3])
        if len(picks)>=5: break
    res[nn]=picks
    for p in picks: print(f'{nn} §{p[4]} {p[0]} | {p[5]}')
os.makedirs(B+'/_edit/work',exist_ok=True)
json.dump({k:[p[:5] for p in v] for k,v in res.items()},open(B+'/_edit/work/marks.json','w'))
