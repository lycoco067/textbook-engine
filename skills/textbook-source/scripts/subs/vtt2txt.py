#!/usr/bin/env python3
"""VTT/SBV 자동자막 → 롤업 중복 제거한 평문. 사용: vtt2txt.py <in> <out>"""
import re,sys
src,out=sys.argv[1],sys.argv[2]
t=open(src,encoding='utf-8').read()
lines=[]
if src.endswith('.sbv'):
    for blk in re.split(r'\n\s*\n',t):
        b=blk.strip().split('\n')
        if len(b)>=2: lines.append(' '.join(b[1:]).strip())
else:
    for l in t.split('\n'):
        l=l.strip()
        if not l or '-->' in l or l.startswith(('WEBVTT','Kind:','Language:','NOTE')) or re.match(r'^\d+$',l): continue
        l=re.sub(r'<[^>]+>','',l).strip()
        if l: lines.append(l)
res=[]
for l in lines:
    if res and (l==res[-1] or res[-1].endswith(l)): continue
    if res and l.startswith(res[-1]): res[-1]=l; continue
    res.append(l)
res=[l for l in res if l not in ('[음악]','[박수]')]
txt=' '.join(res)
# 40자 안팎으로 줄 나눠 읽기 쉽게
words=txt.split(); buf=[];cur=''
for w in words:
    if len(cur)+len(w)>80: buf.append(cur); cur=w
    else: cur=(cur+' '+w).strip()
buf.append(cur)
open(out,'w',encoding='utf-8').write('\n'.join(buf)+'\n')
print(out,len(txt))
