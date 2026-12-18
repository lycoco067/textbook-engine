# 긴 단락을 전환어 앞에서 나눈다(질문-답은 안 끊음). 사용: BOOK_ROOT=<책 폴더> python3 split_paras.py [장번호...]
import re,glob,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','engine'))
import textcheck as T
B=os.path.abspath(os.environ.get('BOOK_ROOT','.'))
SHIFT=re.compile(r'^(?:\*\*)?(그런데|그러면|그러나|하지만|이제|또 |또한|한편|다음|첫째|둘째|셋째|넷째|다섯째|마지막으로|이처럼|이렇게|그러므로|따라서|그래서|반대로|결국|여기서|\d+절|요한계시록|성경은|예수님께서|하나님께서)')
def safe_split(t):
    out=[];start=0;depth=0
    for i,ch in enumerate(t):
        if ch in '“「(‘': depth+=1
        elif ch in '”」)’': depth=max(0,depth-1)
        elif ch=='"': depth = 1-depth if depth<=1 else depth
        if ch in '.?!' and depth==0 and i+1<len(t) and t[i+1]==' ':
            j=i+1
            out.append(t[start:j]); start=j+1
    out.append(t[start:])
    return [s for s in out if s.strip()]
def ecount(s): return len(T.sentences(s))
def plan(S):
    k=len(S); INF=10**9; best=[INF]*(k+1); prev=[-1]*(k+1); best[0]=0
    for j in range(1,k+1):
        for i in range(j):
            n=sum(ecount(x) for x in S[i:j])
            c=0 if n<=5 else 100*(n-5)
            if j-i==1 and k>1: c+=6
            if i>0:
                c+=3
                if SHIFT.match(S[i]): c-=2
                if S[i-1].rstrip().endswith('?'): c+=50
            if best[i]+c<best[j]: best[j]=best[i]+c; prev[j]=i
    cuts=[];j=k
    while j>0: cuts.append((prev[j],j)); j=prev[j]
    return cuts[::-1]
only=sys.argv[1:] 
tot=0
for f in sorted(glob.glob(B+'/chapters/*.md')):
    nn=os.path.basename(f)[:2]
    if only and nn not in only: continue
    raw=open(f,encoding='utf-8').read().split('\n')
    summ=False; new=[]; n=0
    for ln in raw:
        if ln.startswith('## 한눈에 보기'): summ=True
        s=ln.strip()
        if (not summ and s and not re.match(r'^(#|>|\||!\[|-|\*\s|\d+\.\s|```|---|[a-z_]+:)',s) and ecount(ln)>5):
            S=safe_split(ln)
            if len(S)>1:
                chunks=[' '.join(S[a:b]) for a,b in plan(S)]
                if len(chunks)>1: new.append('\n\n'.join(chunks)); n+=1; continue
        new.append(ln)
    open(f,'w',encoding='utf-8').write('\n'.join(new)); tot+=n; print(nn,n)
print('total',tot)
