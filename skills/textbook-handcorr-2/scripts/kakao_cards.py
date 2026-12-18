#!/usr/bin/env python3
"""카톡 캡처 → 카드 세트(사진 + 바로 아래 지시 말풍선 한 덩어리) 자르기. 2026-12-10 종말론 수정 2차에서 만듦.

사용: cd <수정N차 폴더> && mkdir -p crop && python3 kakao_cards.py [--swap k37:k38]   (카톡/k01.jpeg~ 를 읽어 crop/final/sNN.jpg)
- 캡처 이름은 k01, k02 … 순서대로(채팅 위→아래). 순서가 뒤바뀐 캡처가 있으면 아래 SWAP 에 적는다.
- 1단계 seg: 화면마다 사진(P)·노란 말풍선(Y) 구간을 찾는다(배경색 대비, 날짜 알약 제외).
- 2단계 cards: 온전히 보이는 지시 말풍선마다 바로 위 사진과 함께 자른다. 사진이 화면 위로 잘렸으면 앞 캡처에서 아래 30줄이 맞는 자리를 찾아 윗부분을 이어 붙인다.
  긴 말풍선(화면 아래로 잘림)은 다음 캡처에서 끝 40줄이 맞는 자리부터 이어 붙인다(오른쪽 떠 있는 버튼 자리는 비교에서 뺀다). 겹치는 줄이 없으면 잇지 않는다(다른 말풍선이 붙는 것 방지).
- 결과 수 = 저자 지시 말풍선 수. 저자가 말한 개수와 다르면 멈추고 맞춘다.
"""
# ===== 1단계 seg =====
from PIL import Image
import numpy as np, json
import glob,os,sys
SWAP=[tuple(x.split(':')) for x in (sys.argv[sys.argv.index('--swap')+1].split(',') if '--swap' in sys.argv else [])]   # 예) --swap k37:k38 (종말론 수정 2차)
order=sorted(os.path.basename(p)[:-5] for p in glob.glob('카톡/k*.jpeg'))
for a_,b_ in SWAP:
    a,b=order.index(a_),order.index(b_); order[a],order[b]=order[b],order[a]
TOP,BOT=145,1245
def isyel(px): return (px[...,0]>220)&(px[...,1]>190)&(px[...,2]<130)
segs=[]
for k in order:
    im=np.array(Image.open(f'카톡/{k}.jpeg').convert('RGB')).astype(int)
    bgc=im[:,30]
    typ=[]
    for y in range(TOP,BOT):
        row=im[y,190:640]
        yel=isyel(row).sum()
        nonbg=(np.abs(row-bgc[y]).sum(1)>20).sum()
        typ.append('Y' if yel>60 else ('P' if nonbg>200 else '.'))
    y=0
    while y<len(typ):
        t=typ[y]
        if t=='.': y+=1; continue
        j=y
        while j<len(typ) and (typ[j]==t or (typ[j]=='.' and any(typ[j2]==t for j2 in range(j+1,min(j+4,len(typ)))))): j+=1
        y0,y1=y+TOP,j+TOP
        if y1-y0>=20:
            sub=im[y0:y1,150:645]
            m=(isyel(sub).mean(0)>0.3) if t=='Y' else ((np.abs(sub-bgc[y0:y1,None,:]).sum(2)>20).mean(0)>0.6)
            xs=np.where(m)[0]
            x0,x1=(150+int(xs.min()),150+int(xs.max())) if len(xs) else (190,640)
            if t=='P' and x1-x0<350: y=j; continue   # 날짜 구분 알약
            segs.append(dict(k=k,t=t,y0=int(y0),y1=int(y1),x0=x0,x1=x1,cut_top=bool(y0<=TOP+12),cut_bot=bool(y1>=BOT-12)))
        y=j
json.dump(segs,open('crop/segs.json','w'))
print(len(segs))

# ===== 2단계 cards =====
import shutil
segs=json.load(open('crop/segs.json'))

F={k:Image.open(f'카톡/{k}.jpeg').convert('RGB') for k in order}
L={k:np.array(F[k].convert('L')).astype(float) for k in order}
fr={k:[s for s in segs if s['k']==k] for k in order}
def full(s): return not(s['cut_top'] or s['cut_bot'])
def fpY(s): return np.array(F[s['k']].convert('L').crop((s['x0'],s['y0'],s['x1'],s['y1'])).resize((64,48))).astype(float)
cards=[]
for fi,k in enumerate(order):
    ss=fr[k]
    for j,s in enumerate(ss):
        if s['t']!='Y' or not full(s): continue
        if j==0 or ss[j-1]['t']!='P' or s['y0']-ss[j-1]['y1']>45: continue
        p=ss[j-1]
        c=dict(fi=fi,k=k,P=p,Y=s,fp=fpY(s))
        dup=None
        for d in cards[-4:]:
            if abs((d['Y']['y1']-d['Y']['y0'])-(s['y1']-s['y0']))<=4 and np.abs(d['fp']-c['fp']).mean()<10: dup=d;break
        if dup:
            # 사진이 더 많이 보이는 쪽을 고른다
            if (full(p) and not full(dup['P'])) or (full(p)==full(dup['P']) and p['y1']-p['y0']>dup['P']['y1']-dup['P']['y0']):
                cards[cards.index(dup)]=c
            continue
        cards.append(c)
def prev_photo(c):
    """사진이 화면 위로 잘렸으면 앞 캡처에서 같은 사진(아래쪽 줄이 맞는 것)을 찾는다."""
    p=c['P']; B=L[p['k']]
    X0,X1=p['x0']+10,min(p['x1']-10,555)   # 오른쪽 떠 있는 버튼 자리 뺌
    tail=B[p['y1']-30:p['y1'],X0:X1]
    for back in (1,2):
        if c['fi']-back<0: break
        k=order[c['fi']-back]; A=L[k]
        for q in fr[k]:
            if q['t']!='P': continue
            best=(1e9,None)
            for y in range(q['y0']+30,q['y1']+1):
                w=A[y-30:y,X0:X1]
                if w.shape!=tail.shape: continue
                e=np.abs(w-tail).mean()
                if e<best[0]: best=(e,y)
            if best[0]<10:
                return k,q,best[1]   # A의 y 행 = B의 p['y1'] 행
    return None
os.makedirs('crop/card',exist_ok=True)
for f in os.listdir('crop/card'): os.remove('crop/card/'+f)
meta=[]
for n,c in enumerate(cards,1):
    p,s,k=c['P'],c['Y'],c['k']
    img=F[k].crop((0,p['y0'],648,s['y1']+8))
    if p['cut_top']:
        r=prev_photo(c)
        if r:
            ka,q,yA=r
            # A 에서 사진 위쪽(q.y0) ~ B 의 사진 첫 줄에 해당하는 행까지
            yA0=yA-(p['y1']-p['y0'])
            if q['y0']<yA0:
                top=F[ka].crop((0,q['y0'],648,yA0))
                im=Image.new('RGB',(648,top.height+img.height)); im.paste(top,(0,0)); im.paste(img,(0,top.height)); img=im
    img.save(f'crop/card/c{n:02d}.jpg',quality=90)
    meta.append(dict(n=n,k=k,P=[p['y0'],p['y1'],p['cut_top']],Y=[s['y0'],s['y1']]))
json.dump(meta,open('crop/cards.json','w'))
print(len(cards), sum(1 for c in cards if c['P']['cut_top']))

# ---- 한 화면에 다 안 들어온 긴 말풍선: 앞 화면(사진+말풍선 윗부분) + 다음 화면(나머지)을 겹치는 줄로 잇는다
def ytop(k,s): return L[k][s['y0']:s['y0']+40, s['x0']+5:s['x1']-5]
have=[(c['fi'],np.array(F[c['k']].convert('L').crop((c['Y']['x0'],c['Y']['y0'],c['Y']['x1'],c['Y']['y0']+80)).resize((96,24))).astype(float)) for c in cards]
extra=[]
for fi,k in enumerate(order):
    ss=fr[k]
    for j,s in enumerate(ss):
        if s['t']!='Y' or not s['cut_bot']: continue
        if j==0 or ss[j-1]['t']!='P' or s['y0']-ss[j-1]['y1']>45: continue
        sig=np.array(F[k].convert('L').crop((s['x0'],s['y0'],s['x1'],s['y0']+80)).resize((96,24))).astype(float)
        if any(abs(hf-fi)<=2 and np.abs(h-sig).mean()<5 for hf,h in have): continue
        p=ss[j-1]
        if not p['cut_top'] and any(c['fi']==fi+1 for c in cards): continue   # 다음 화면에 온전히 나온 말풍선(중복)
        parts=[F[k].crop((0,p['y0'],648,s['y1']))]
        if p['cut_top']:
            r=prev_photo(dict(P=p,fi=fi))
            if r:
                ka,q,yA=r; yA0=yA-(p['y1']-p['y0'])
                if q['y0']<yA0: parts.insert(0,F[ka].crop((0,q['y0'],648,yA0)))
        last=(k,s)
        for nxt in order[fi+1:fi+4]:
            q=next((x for x in fr[nxt] if x['t']=='Y'),None)
            if not q: break
            A=L[last[0]]; B=L[nxt]; sA=last[1]
            X0,X1=sA['x0']+5,min(sA['x1']-5,555)   # 오른쪽 떠 있는 버튼 자리 뺌
            tail=A[sA['y1']-40:sA['y1'],X0:X1]
            best=(1e9,None)
            for y in range(q['y0']+40,q['y1']+1):
                w=B[y-40:y,X0:X1]
                if w.shape==tail.shape:
                    e=np.abs(w-tail).mean()
                    if e<best[0]: best=(e,y)
            if tail.std()<15: best=(1e9,None)   # 글자가 거의 없는 노란 바탕끼리는 엉뚱한 자리에 맞는다
            if best[0]>=6 and not q['cut_top']: break   # 겹치는 줄이 없고 화면 위에서 잘린 것도 아니면 다른 말풍선
            y0=best[1] if best[0]<6 else q['y0']
            parts.append(F[nxt].crop((0,y0,648,q['y1']+(8 if not q['cut_bot'] else 0))))
            if not q['cut_bot']: break
            last=(nxt,q)
        H=sum(x.height for x in parts); im=Image.new('RGB',(648,H)); yy=0
        for x in parts: im.paste(x,(0,yy)); yy+=x.height
        have.append((fi,sig)); extra.append((fi,k,p['y0'],im))
for fi,k,y0,im in extra:
    meta.append(dict(n=None,k=k,P=[y0],stitched=True,fi=fi)); im.save(f'crop/card/x_{k}_{y0}.jpg',quality=90)
# 순서대로 다시 번호
items=[(order.index(m['k']), m['P'][0], (f"crop/card/c{m['n']:02d}.jpg" if m['n'] else f"crop/card/x_{m['k']}_{m['P'][0]}.jpg")) for m in meta]
items.sort()
os.makedirs('crop/final',exist_ok=True)
for f in os.listdir('crop/final'): os.remove('crop/final/'+f)
for n,(_,_,f) in enumerate(items,1): shutil.copy(f,f'crop/final/s{n:02d}.jpg')
print('긴 말풍선',len(extra),'합계',len(items))
