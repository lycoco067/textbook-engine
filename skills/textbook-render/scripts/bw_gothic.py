# 도표 글꼴 붓글씨 → 굵은 고딕. 글자 겹침·상자 밖 삐침은 자동 축소, 선 위 글자는 흰 테두리.
# svg_bw/(흑백 색 변환본) → svg_gothic/ + assets_gray/*.png (크롬 헤드리스, 2배 해상도)
import glob, re, sys
from playwright.sync_api import sync_playwright

SCALE = 0.88  # 고딕이 붓글씨보다 넓어서 전체 글자 크기를 줄인다

JS = r'''() => {
 const svg=document.querySelector('svg'); const vb=svg.viewBox.baseVal;
 const T=[...svg.querySelectorAll('text')];
 T.forEach(t=>{ if(!t.dataset.fs0){ t.dataset.fs0=parseFloat(getComputedStyle(t).fontSize); t.style.fontSize=t.dataset.fs0+'px'; } });
 const sr=svg.getBoundingClientRect(), k=vb.width/sr.width;
 const bb=e=>{const r=e.getBoundingClientRect();return {x0:(r.left-sr.left)*k,y0:(r.top-sr.top)*k,x1:(r.right-sr.left)*k,y1:(r.bottom-sr.top)*k};};
 const rects=[...svg.querySelectorAll('rect')].map(e=>({b:bb(e),sw:parseFloat(getComputedStyle(e).strokeWidth)||0})).filter(o=>o.b.x1-o.b.x0>40&&o.b.y1-o.b.y0>25);
 const circs=[...svg.querySelectorAll('circle')].map(e=>{const b=bb(e);return {cx:(b.x0+b.x1)/2,cy:(b.y0+b.y1)/2,r:(b.x1-b.x0)/2,b};});
 const big=circs.filter(c=>c.r>40), dots=circs.filter(c=>c.r>2&&c.r<=14);
 const inR=(p,b,m)=>p[0]>=b.x0+m&&p[0]<=b.x1-m&&p[1]>=b.y0+m&&p[1]<=b.y1-m;
 const ov=(a,b)=>Math.min(a.x1,b.x1)-Math.max(a.x0,b.x0)>1.5&&Math.min(a.y1,b.y1)-Math.max(a.y0,b.y0)>1.5;
 let log=[];
 for(let it=0;it<60;it++){
  let bad=new Set(); const B=T.map(bb);
  for(let i=0;i<T.length;i++){
    const a=B[i]; if(a.x1-a.x0<1) continue;
    const c=[(a.x0+a.x1)/2,(a.y0+a.y1)/2];
    // 가장 작은 둘러싼 상자 안에 들어가야 한다
    let box=null; rects.forEach(o=>{ if(inR(c,o.b,0)){ const A=(o.b.x1-o.b.x0)*(o.b.y1-o.b.y0); if(!box||A<box.A) box={...o,A}; }});
    if(box){ const m=box.sw/2+4; if(a.x0<box.b.x0+m||a.x1>box.b.x1-m||a.y0<box.b.y0+m-2||a.y1>box.b.y1-m+2) bad.add(i); }
    else if(a.x0<4||a.x1>vb.width-4) bad.add(i);
    big.forEach(o=>{ const d=Math.hypot(c[0]-o.cx,c[1]-o.cy); if(d<o.r){ for(const p of [[a.x0,a.y0],[a.x1,a.y0],[a.x0,a.y1],[a.x1,a.y1]]) if(Math.hypot(p[0]-o.cx,p[1]-o.cy)>o.r-4) bad.add(i);} });
    dots.forEach(o=>{ if(ov(a,o.b)) bad.add(i); });
    for(let j=i+1;j<T.length;j++){ const b=B[j]; if(b.x1-b.x0<1) continue;
      const ox=Math.min(a.x1,b.x1)-Math.max(a.x0,b.x0), oy=Math.min(a.y1,b.y1)-Math.max(a.y0,b.y0);
      if(ox>1.5 && oy>(Math.min(a.y1-a.y0,b.y1-b.y0))*0.3){ bad.add(i); bad.add(j); }
    }
  }
  if(!bad.size) break;
  let moved=false;
  bad.forEach(i=>{const t=T[i]; const f=parseFloat(t.style.fontSize), f0=parseFloat(t.dataset.fs0);
    if(f>f0*0.6){ t.style.fontSize=(f*0.96)+'px'; moved=true; }});
  if(!moved){ log.push('unresolved:'+[...bad].map(i=>T[i].textContent.trim()).join(' | ')); break; }
 }
 // 글자를 맨 위 레이어로: 상속 속성·누적 투명도·좌표변환을 글자에 박고 svg 끝으로 옮긴다
 T.forEach(t=>{
   const cs=getComputedStyle(t); let op=1; for(let e=t;e&&e!==svg;e=e.parentElement){ op*=parseFloat(getComputedStyle(e).opacity); }
   const m=t.getCTM(); const keep={fill:cs.fill,fontFamily:cs.fontFamily,fontWeight:cs.fontWeight,textAnchor:cs.textAnchor,fontStyle:cs.fontStyle,letterSpacing:cs.letterSpacing,dominantBaseline:cs.dominantBaseline};
   t.setAttribute('transform',`matrix(${m.a},${m.b},${m.c},${m.d},${m.e},${m.f})`);
   Object.assign(t.style,keep); t.style.opacity=op; svg.appendChild(t);
 });
 // 선이 글자를 지나가도 읽히게 흰 테두리(헤일로)
 T.forEach(t=>{ const f=parseFloat(t.style.fontSize); t.style.paintOrder='stroke'; t.style.stroke='#fff'; t.style.strokeWidth=(f*0.22)+'px'; t.style.strokeLinejoin='round'; });
 const shrunk=T.filter(t=>parseFloat(t.style.fontSize)<parseFloat(t.dataset.fs0)-0.01).map(t=>t.textContent.trim()+'@'+(parseFloat(t.style.fontSize)/t.dataset.fs0).toFixed(2));
 return {w:vb.width,h:vb.height,log,shrunk};
}'''

def lit(pairs):
    return [(re.escape(a), (lambda v: (lambda m: v))(b)) for a, b in pairs]

# 자동 축소로 안 풀리는 자리는 원본 좌표를 직접 옮긴다
FIX = {
 '02_구도2강_칠판': [
   (r'(<text x="(?:170|480|790)" y=")(502|552|594)(")', lambda m: m.group(1)+str(int(m.group(2))-14)+m.group(3)),
   (r'y1="624" x2="(280|560|800)" y2="684"', lambda m: 'y1="632" x2="%s" y2="684"' % m.group(1)),
   (r'(<text x="(?:280|560|800)" y=")612(")', lambda m: m.group(1)+'622'+m.group(2))],
 '14_실체와두증인_칠판': lit([
   ('<line x1="510" y1="548" x2="510" y2="612"', '<line x1="510" y1="548" x2="510" y2="596"'),
   ('points="510,622 500,602 520,602"', 'points="510,606 500,588 520,588"'),
   ('<text x="480" y="700" font-size="38"', '<text x="480" y="640" font-size="38"')]) + [
   (r'\s*<line x1="480" y1="650" x2="480" y2="688"[^>]*/>', lambda m: '')],
 '15_핵심개관_칠판': lit([
   ('<text x="92" y="296" font-size="44"', '<text x="90" y="296" font-size="38"'),
   ('<line x1="158" y1="282" x2="218" y2="282"', '<line x1="146" y1="282" x2="186" y2="282"'),
   ('points="222,282 202,271 202,293"', 'points="192,282 176,272 176,292"'),
   ('<text x="318" y="296" font-size="44"', '<text x="300" y="296" font-size="38"'),
   ('<line x1="430" y1="282" x2="490" y2="282"', '<line x1="410" y1="282" x2="450" y2="282"'),
   ('points="494,282 474,271 474,293"', 'points="456,282 440,272 440,292"'),
   ('<text x="554" y="296" font-size="44"', '<text x="506" y="296" font-size="38"'),
   ('<line x1="600" y1="282" x2="660" y2="282"', '<line x1="554" y1="282" x2="594" y2="282"'),
   ('points="664,282 644,271 644,293"', 'points="600,282 584,272 584,292"'),
   ('<text x="724" y="296" font-size="44"', '<text x="652" y="296" font-size="38"'),
   ('<text x="724" y="334" font-size="26"', '<text x="652" y="334" font-size="26"'),
   ('<line x1="790" y1="282" x2="850" y2="282"', '<line x1="712" y1="282" x2="752" y2="282"'),
   ('points="856,282 834,270 834,294"', 'points="760,282 742,271 742,293"'),
   ('<text x="900" y="296" font-size="50" fill="#333333">종 들</text>', '<text x="818" y="296" font-size="42" fill="#333333">종들</text>'),
   ('<text x="900" y="338" font-size="25"', '<text x="818" y="338" font-size="25"')]),
 # 종말론
 '14_복과저주2_칠판': lit([
   ('<text x="580" y="256" text-anchor="middle" font-size="19"', '<text x="580" y="306" text-anchor="middle" font-size="19"')]),
 # 종교개혁 — 맨 아래 한 줄이 원본에서도 테두리(y=870) 위에 앉아 있어 고딕으로 바꾸면 0.59배까지 줄어든다
 '06_덧입음_칠판': lit([('<text x="480" y="866"', '<text x="480" y="858"')]),
}


def render(work, names):
    """work/svg_bw/*.svg → work/svg_gothic/*.svg + work/assets_gray/*.png"""
    import os
    os.makedirs(work+'/svg_gothic', exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        for n in names:
            s = open(f'{work}/svg_bw/{n}.svg').read()
            for pat, rep in FIX.get(n, []):
                s, c = re.subn(pat, rep, s)
                assert c, (n, pat)
            s = s.replace("font-family=\"'나눔손글씨 붓','Nanum Brush Script',cursive\"", "font-family=\"'Apple SD Gothic Neo',sans-serif\" font-weight=\"700\"")
            s = re.sub(r'font-size="([\d.]+)"', lambda m: 'font-size="%.1f"' % (float(m.group(1)) * SCALE), s)
            s = re.sub(r'font-size:\s*([\d.]+)px', lambda m: 'font-size:%.1fpx' % (float(m.group(1)) * SCALE), s)
            s = s.replace("'나눔손글씨 붓'", "'Apple SD Gothic Neo'").replace("'Nanum Brush Script'", "'Apple SD Gothic Neo'")
            m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
            W, H = float(m.group(1)), float(m.group(2))
            pg = br.new_page(viewport={'width': int(W), 'height': int(H)}, device_scale_factor=2)
            pg.set_content('<html><body style="margin:0;background:#fff">' + s.replace('<svg ', '<svg style="display:block" ', 1) + '</body></html>')
            pg.wait_for_timeout(150)
            r = pg.evaluate(JS)
            open(f'{work}/svg_gothic/{n}.svg', 'w').write(pg.evaluate("()=>document.querySelector('svg').outerHTML"))
            pg.locator('svg').screenshot(path=f'{work}/assets_gray/{n}.png')
            pg.close()
            print('  도표', n, 'shrunk:', r['shrunk'][:6], r['log'])
        br.close()
