// 펼침면 점묘 상징 라이브러리.
// 좌표계: 가로 1000, 점은 y 200~620에 뿌리고 svg viewBox(0 180 1000 404)로 586 위만 보인다.
// 왼쪽 반(x<500)은 검정 #2a2a2a, 오른쪽 반은 책별 dotAccent. 상징 안쪽은 굵은 점, 바깥은 후광처럼 흩어진다.
// 새 상징은 S.<이름> = {in:(x,y)=>bool, hole?:(x,y)=>bool} 하나만 더하면 된다.
// hole = 상징 속 빈 공간(시계 판, 문틈). 그 안에는 후광 점을 뿌리지 않아 모양이 읽힌다.
(function(){
  const cx=500, D=Math.PI/180;
  const cv=document.createElement('canvas').getContext('2d');
  const poly=(pts)=>{const p=new Path2D();p.moveTo(...pts[0]);pts.slice(1).forEach(q=>p.lineTo(...q));p.closePath();return p};
  const mirror=(half)=>half.concat(half.map(p=>[2*cx-p[0],p[1]]).reverse());
  const inP=(path,rule)=>(x,y)=>cv.isPointInPath(path,x,y,rule||'nonzero');
  const seg=(ox,oy,a,l,w)=>(x,y)=>{const ux=Math.cos(a),uy=Math.sin(a),px=x-ox,py=y-oy,t=px*ux+py*uy;return t>=0&&t<=l&&Math.abs(-px*uy+py*ux)<w/2};
  const any=(...fs)=>(x,y)=>fs.some(f=>f(x,y));
  const S={};

  // human: 사람
  S.human=(()=>{const b=poly(mirror([[510,338],[550,348],[580,366],[596,440],[608,548],[588,552],[576,446],[554,404],[540,470],[544,520],[548,600],[508,600],[503,520]]));b.ellipse(cx,300,32,37,0,0,6.2832);return {in:inP(b)}})();

  // keychain: 열쇠와 사슬
  S.keychain=(()=>{const K=new Path2D();K.arc(500,272,60,0,6.2832);K.moveTo(530,272);K.arc(500,272,30,0,6.2832);
    const SH=new Path2D();SH.rect(478,326,44,258);SH.rect(522,500,80,32);SH.rect(522,548,56,32);
    const L=[];const n=13;for(let k=0;k<n;k++){const t=k/(n-1),x=210+580*t,y=400+50*(1-Math.pow(2*t-1,2)),a=Math.atan2(100*(1-2*t)/580*2,1);
      const p=new Path2D();if(k%2==0){p.ellipse(x,y,36,22,a,0,6.2832);p.ellipse(x,y,20,8,a,0,6.2832)}else{p.ellipse(x,y,34,9,a,0,6.2832)}L.push(p)}
    return {in:(x,y)=>cv.isPointInPath(K,x,y,'evenodd')||cv.isPointInPath(SH,x,y)||L.some(p=>cv.isPointInPath(p,x,y,'evenodd'))}})();

  // clock: 자정 직전의 밤 시계(큰 눈금 4개)
  S.clock=(()=>{const ox=500,oy=400,R=176;const f=(x,y)=>{const d=Math.hypot(x-ox,y-oy);
    if(d>R-24&&d<R)return true;
    for(let k=0;k<4;k++){if(seg(ox,oy,(-90+k*90)*D,R-26,14)(x,y)&&d>R-62)return true}
    for(let k=0;k<12;k++){if(k%3==0)continue;const b=(-90+k*30)*D;if(Math.hypot(x-ox-Math.cos(b)*(R-44),y-oy-Math.sin(b)*(R-44))<7)return true}
    return seg(ox,oy,-120*D,R-58,10)(x,y)||seg(ox,oy,-93*D,R-92,16)(x,y)||d<15};
    return {in:f,hole:(x,y)=>Math.hypot(x-ox,y-oy)<R-24}})();

  // robe: 두루마기. 속은 비워 윤곽만 (흰옷이 읽히게)
  S.robe=(()=>{const b=poly(mirror([[500,262],[528,262],[548,272],[612,300],[668,388],[636,404],[592,346],[604,584],[500,584]]));
    const st=(x,y)=>{cv.lineWidth=26;return cv.isPointInStroke(b,x,y)};
    const neck=poly([[472,262],[528,262],[500,306]]);
    return {in:(x,y)=>st(x,y)||(cv.isPointInPath(neck,x,y)),hole:(x,y)=>cv.isPointInPath(b,x,y)}})();

  // roads: 세 갈래 길
  S.roads=(()=>{const L=poly([[470,584],[530,584],[512,470],[488,470]]);
    const a=poly([[488,474],[512,474],[360,250],[338,262]]),b=poly([[490,474],[510,474],[506,232],[494,232]]),c=poly([[488,474],[512,474],[662,262],[640,250]]);
    return {in:any(inP(L),inP(a),inP(b),inP(c))}})();

  // ajar: 살짝 열린 문 (무늬 없음, 경첩 왼쪽, 오른쪽 틈)
  S.ajar=(()=>{const fr=new Path2D();fr.rect(392,226,216,358);fr.rect(416,250,168,334);
    const pn=poly([[416,250],[528,280],[528,584],[416,584]]);
    const kb=(x,y)=>Math.hypot(x-514,y-430)<9;const f=inP(fr,'evenodd'),g=inP(pn);
    return {in:(x,y)=>f(x,y)||(g(x,y)&&!kb(x,y)),hole:(x,y)=>x>416&&x<584&&y>250}})();

  // jar: 물항아리 (지금은 안 씀)
  S.jar=(()=>{const p=new Path2D();p.moveTo(470,236);p.lineTo(530,236);p.lineTo(530,262);p.quadraticCurveTo(522,280,540,292);
    p.bezierCurveTo(632,318,640,470,592,540);p.lineTo(560,584);p.lineTo(440,584);p.lineTo(408,540);p.bezierCurveTo(360,470,368,318,460,292);p.quadraticCurveTo(478,280,470,262);p.closePath();
    p.rect(452,224,96,16);return {in:inP(p)}})();

  // door: 좁은 문(아치). ajar 문과 닮아서 다시 쓸 땐 바꿀 것
  S.door=(()=>{const p=new Path2D();p.moveTo(440,584);p.lineTo(440,320);p.arc(500,320,60,Math.PI,0);p.lineTo(560,584);p.closePath();
    const q=new Path2D();q.moveTo(462,584);q.lineTo(462,326);q.arc(500,326,38,Math.PI,0);q.lineTo(538,584);q.closePath();
    const o=inP(p),h=inP(q);return {in:(x,y)=>o(x,y)&&!h(x,y),hole:h}})();

  // tablets: 두 돌판
  S.tablets=(()=>{const t=(l)=>{const p=new Path2D();p.moveTo(l,584);p.lineTo(l,320);p.arc(l+68,320,68,Math.PI,0);p.lineTo(l+136,584);p.closePath();return p};
    return {in:any(inP(t(356)),inP(t(508)))}})();

  // rod: 싹 난 지팡이 (지금은 안 씀)
  S.rod=(()=>{const st=seg(500,584,-90*D,340,30);const lf=(x0,y0,a)=>{const p=new Path2D();p.ellipse(x0,y0,46,18,a,0,6.2832);return inP(p)};
    const bud=(x0,y0,r)=>(x,y)=>Math.hypot(x-x0,y-y0)<r;
    return {in:any(st,lf(456,300,-30*D),lf(544,300,30*D),lf(458,366,-20*D),lf(542,390,20*D),lf(462,450,-25*D),bud(500,234,20),bud(468,258,14),bud(532,258,14))}})();

  // tomb: 돌이 굴려진 빈 무덤 (2026-12-07)
  S.tomb=(()=>{const m=new Path2D();m.moveTo(300,584);m.lineTo(300,420);m.bezierCurveTo(300,300,600,300,600,420);m.lineTo(600,584);m.closePath();
    const o=new Path2D();o.moveTo(400,584);o.lineTo(400,470);o.arc(450,470,50,Math.PI,0);o.lineTo(500,584);o.closePath();
    const st=(x,y)=>Math.hypot(x-660,y-524)<62&&Math.hypot(x-660,y-524)>0;
    const mi=inP(m),oh=inP(o);return {in:(x,y)=>(mi(x,y)&&!oh(x,y))||st(x,y),hole:oh}})();

  // alphaomega: 알파와 오메가 (2026-12-07)
  S.alphaomega=(()=>{const A=any(seg(300,584,Math.atan2(-304,80),Math.hypot(80,304),34),seg(460,584,Math.atan2(-304,-80),Math.hypot(80,304),34),(x,y)=>y>458&&y<488&&x>336&&x<424);
    const ox=640,oy=392,R=112;const ring=(x,y)=>{const d=Math.hypot(x-ox,y-oy);if(d<R-17||d>R+17)return false;const a=Math.atan2(y-oy,x-ox)/D;return !(a>62&&a<118)};
    const lx=ox-R*Math.cos(62*D),rx=ox+R*Math.cos(62*D),ly=oy+R*Math.sin(62*D);
    const O=any(ring,(x,y)=>Math.abs(x-lx)<16&&y>ly-6&&y<566,(x,y)=>Math.abs(x-rx)<16&&y>ly-6&&y<566,(x,y)=>y>552&&y<584&&x>lx-60&&x<lx+16,(x,y)=>y>552&&y<584&&x>rx-16&&x<rx+60);
    return {in:any(A,O),hole:(x,y)=>Math.hypot(x-ox,y-oy)<R-17}})();

  // tree: 나무
  S.tree=(()=>{const tr=poly([[470,584],[530,584],[516,420],[484,420]]);const c=new Path2D();
    [[500,330,92],[430,370,62],[570,370,62],[452,290,58],[548,290,58],[500,262,56]].forEach(([x,y,r])=>{c.moveTo(x+r,y);c.arc(x,y,r,0,6.2832)});
    const br=any(seg(500,450,-140*D,80,10),seg(500,440,-40*D,80,10));return {in:any(inP(tr),inP(c),br)}})();

  // rain: 구름 + 빗줄기
  S.rain=(()=>{const c=new Path2D();[[500,270,62],[438,292,48],[562,292,48],[392,312,34],[608,312,34]].forEach(([x,y,r])=>{c.moveTo(x+r,y);c.arc(x,y,r,0,6.2832)});c.rect(392,300,216,46);
    const drops=[];for(let row=0;row<4;row++)for(let k=0;k<6;k++){const x=402+k*40+(row%2)*20,y=378+row*52;if(x>612)continue;drops.push(seg(x,y,105*D,40,14))}
    return {in:any(inP(c),...drops)}})();

  // wineskin: 가죽 부대 (주둥이 · 끈 · 불룩한 몸, 끈 위아래 틈으로 매듭이 읽힌다)
  S.wineskin=(()=>{const p=new Path2D();p.moveTo(480,300);p.bezierCurveTo(470,340,370,350,360,450);p.bezierCurveTo(350,540,420,584,500,584);
    p.bezierCurveTo(590,584,650,540,640,450);p.bezierCurveTo(630,350,530,340,520,300);p.closePath();
    const nk=new Path2D();nk.rect(482,226,36,34);nk.ellipse(500,226,32,11,0,0,6.2832);
    const tie=new Path2D();tie.rect(456,270,88,20);
    return {in:any(inP(p),inP(nk),inP(tie)),hole:(x,y)=>x>440&&x<560&&((y>260&&y<270)||(y>290&&y<300))}})();

  const dot=(x,y,r,col,op)=>`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="${col}" opacity="${op.toFixed(2)}"/>`;

  // uturn: 방향을 트는 U턴 화살표 (2026-12-07)
  S.uturn=(()=>{const a=new Path2D();a.arc(500,370,112,Math.PI,0);a.lineTo(568,370);a.arc(500,370,68,0,Math.PI,true);a.closePath();
    const r=new Path2D();r.rect(568,370,44,214);const l=new Path2D();l.rect(388,370,44,110);
    const h=poly([[338,474],[482,474],[410,572]]);
    return {in:any(inP(a),inP(r),inP(l),inP(h)),hole:(x,y)=>Math.hypot(x-500,y-400)<60&&y>330}})();

  // jordan: 갈라지는 강과 그 사이로 내딛는 발·다리 (2026-12-10)
  // 양쪽 물벽은 위가 두껍고 안쪽 경사선이 가운데 위에서 바깥 아래로 내려가며, 가운데 발(타원)과 다리가 아래로 선다.
  S.jordan=(()=>{const yT=232,dx0=24,dx1=290,yB=450;
    const yd=(dx)=>yT+(dx-dx0)*(yB-yT)/(dx1-dx0);
    const wall=(x,y)=>{const dx=Math.abs(x-cx);return dx>=dx0&&dx<=dx1&&y>=yT&&y<=yd(dx)&&((dx+y*0.12)%34)<22};
    const ring=(x,y)=>{const r=Math.hypot((x-cx)/52,(y-322)/66);return r<=1&&r>=0.72};
    const leg=(x,y)=>y>=330&&y<=584&&(Math.abs(x-452)<=8||Math.abs(x-548)<=8);
    return {in:(x,y)=>wall(x,y)||ring(x,y)||leg(x,y),
      hole:(x,y)=>{const dx=Math.abs(x-cx);return (y>yT+10&&dx<dx1&&y>yd(dx)-4&&dx>0)||(dx<60&&y>250)}}})();

  // trumpet: 나팔 (2026-12-08)
  S.trumpet=(()=>{const p=new Path2D();p.rect(262,383,340,34);
    p.moveTo(226,366);p.lineTo(262,383);p.lineTo(262,417);p.lineTo(226,434);p.closePath();
    p.moveTo(600,383);p.quadraticCurveTo(700,378,772,280);p.lineTo(772,520);p.quadraticCurveTo(700,422,600,417);p.closePath();
    p.rect(392,362,30,76);p.rect(462,362,30,76);
    return {in:inP(p)}})();

  // moon: 초승달 (2026-12-08)
  S.moon=(()=>{const o=new Path2D();o.arc(500,400,180,0,6.2832);
    const cut=(x,y)=>Math.hypot(x-500,y-326)<160;
    return {in:(x,y)=>cv.isPointInPath(o,x,y)&&!cut(x,y),hole:cut}})();

  // chalice: 잔 (2026-12-08)
  S.chalice=(()=>{const p=new Path2D();p.moveTo(372,244);p.lineTo(628,244);p.bezierCurveTo(628,352,584,416,522,428);
    p.lineTo(522,516);p.bezierCurveTo(536,546,592,558,606,570);p.lineTo(606,584);p.lineTo(394,584);p.lineTo(394,570);
    p.bezierCurveTo(408,558,464,546,478,516);p.lineTo(478,428);p.bezierCurveTo(416,416,372,352,372,244);p.closePath();
    p.ellipse(500,472,40,20,0,0,6.2832);
    return {in:inP(p),hole:(x,y)=>Math.abs(x-500)<58&&y>432&&y<548}})();

  // wheat: 이삭 한 줄기 (2026-12-08)
  S.wheat=(()=>{const p=new Path2D();p.rect(491,396,18,188);
    for(let i=0;i<5;i++){const y=276+i*52;
      p.ellipse(466,y+26,19,33,-0.55,0,6.2832);p.ellipse(534,y,19,33,0.55,0,6.2832);}
    p.ellipse(500,244,16,30,0,0,6.2832);
    const leaf=new Path2D();leaf.ellipse(566,530,64,15,-0.6,0,6.2832);leaf.ellipse(436,556,52,13,0.6,0,6.2832);
    return {in:any(inP(p),inP(leaf))}})();


  // lampstands: 두 촛대 (2026-12-08)
  S.lampstands=(()=>{const one=(c)=>{const p=new Path2D();
      p.moveTo(c-72,584);p.lineTo(c+72,584);p.lineTo(c+40,546);p.lineTo(c-40,546);p.closePath();
      p.rect(c-17,330,34,220);p.ellipse(c,446,34,15,0,0,6.2832);
      p.moveTo(c-58,296);p.lineTo(c+58,296);p.lineTo(c+28,338);p.lineTo(c-28,338);p.closePath();
      p.ellipse(c,248,22,40,0,0,6.2832);return inP(p)};
    return {in:any(one(392),one(608))}})();

  // hourglass: 모래시계 (2026-12-08)
  S.hourglass=(()=>{const O=poly([[400,262],[600,262],[514,410],[600,558],[400,558],[486,410]]);
    const I=poly([[440,280],[560,280],[503,405],[560,540],[440,540],[497,405]]);
    const bars=new Path2D();bars.rect(370,232,260,30);bars.rect(370,558,260,30);
    const sand=new Path2D();sand.moveTo(432,540);sand.lineTo(568,540);sand.lineTo(500,478);sand.closePath();
    sand.moveTo(470,345);sand.lineTo(530,345);sand.lineTo(503,405);sand.lineTo(497,405);sand.closePath();sand.rect(496,405,8,80);
    const glass=(x,y)=>cv.isPointInPath(O,x,y)&&!cv.isPointInPath(I,x,y);
    return {in:any(glass,inP(bars),inP(sand)),hole:(x,y)=>cv.isPointInPath(I,x,y)&&!cv.isPointInPath(sand,x,y)}})();

  // figleaf: 잎 (2026-12-08)
  S.figleaf=(()=>{const p=new Path2D();
    p.arc(500,420,122,0,6.2832);
    p.ellipse(500,310,74,98,0,0,6.2832);
    p.ellipse(398,356,68,96,-1.0,0,6.2832);p.ellipse(602,356,68,96,1.0,0,6.2832);
    p.ellipse(414,476,60,76,-2.2,0,6.2832);p.ellipse(586,476,60,76,2.2,0,6.2832);
    const st=new Path2D();st.rect(490,500,20,84);
    const vein=any(seg(500,500,-90*D,270,9),seg(500,500,-142*D,180,8),seg(500,500,-38*D,180,8),seg(500,500,-205*D,120,7),seg(500,500,25*D,120,7));
    const leaf=inP(p);
    return {in:(x,y)=>(leaf(x,y)&&!vein(x,y))||inP(st)(x,y),hole:vein}})();

  // talents: 다섯·둘·하나 동전 더미 (2026-12-08)
  S.talents=(()=>{const p=new Path2D();const cols=[[300,5],[520,2],[715,1]];const R=82,E=20,T=24,G=72,B=540;
    for(const [cx,n] of cols)for(let i=0;i<n;i++){const y=B-i*G;
      p.moveTo(cx+R,y+T);p.ellipse(cx,y+T,R,E,0,0,6.2832);p.rect(cx-R,y,2*R,T);p.moveTo(cx+R,y);p.ellipse(cx,y,R,E,0,0,6.2832);}
    const ins=inP(p);
    return {in:ins,hole:(x,y)=>!ins(x,y)&&cols.some(([cx,n])=>Math.abs(x-cx)<R+10&&y>B-(n-1)*G-26&&y<B+T+26)}})();


  // crown: 왕관 (2026-12-08)
  S.crown=(()=>{const p=poly([[330,520],[330,320],[415,420],[500,290],[585,420],[670,320],[670,520]]);
    const band=new Path2D();band.rect(330,520,340,58);
    const gem=new Path2D();gem.arc(330,296,28,0,6.2832);gem.moveTo(528,262);gem.arc(500,262,28,0,6.2832);gem.moveTo(698,296);gem.arc(670,296,28,0,6.2832);
    const hole=(x,y)=>Math.hypot(x-500,y-549)<17||Math.hypot(x-410,y-549)<14||Math.hypot(x-590,y-549)<14;
    return {in:(x,y)=>any(inP(p),inP(band),inP(gem))(x,y)&&!hole(x,y),hole}})();

  // scales: 저울 (2026-12-08)
  S.scales=(()=>{const p=new Path2D();
    p.rect(484,290,32,272);p.rect(390,556,220,28);p.moveTo(526,272);p.arc(500,272,26,0,6.2832);p.rect(240,300,520,28);
    const bowl=(ox)=>(x,y)=>y>=470&&((x-ox)/108)**2+((y-470)/52)**2<=1;
    const ch=any(seg(270,326,(180-62)*D,166,22),seg(270,326,62*D,166,22),seg(730,326,(180-62)*D,166,22),seg(730,326,62*D,166,22));
    const hole=(x,y)=>[270,730].some(ox=>y>334&&y<466&&Math.abs(x-ox)<(y-334)*0.5)||(Math.abs(x-500)>34&&Math.abs(x-500)<150&&y>350&&y<550);
    return {in:any(inP(p),bowl(270),bowl(730),ch),hole}})();

  // fish: 물고기 한 마리 (2026-12-08)
  S.fish=(()=>{const b=new Path2D();b.ellipse(468,410,200,102,0,0,6.2832);
    const tail=poly([[630,410],[792,292],[770,410],[792,528]]);
    const eye=(x,y)=>(x-350)**2+(y-386)**2<=20*20;
    return {in:(x,y)=>(inP(b)(x,y)&&!eye(x,y))||inP(tail)(x,y),hole:eye}})();

  // blooddrop: 핏방울
  S.blooddrop=(()=>{const p=new Path2D();p.moveTo(500,232);p.bezierCurveTo(522,304,614,372,614,470);
    p.arc(500,470,114,0,Math.PI);p.bezierCurveTo(386,372,478,304,500,232);p.closePath();return {in:inP(p)}})();

  // 앞표지 상징
  window.drawSymbol=function(svg,name,acc){
    const sh=S[name]; if(!sh) throw new Error('상징 없음: '+name);
    let seed=11; const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
    let s='';
    for(let i=0;i<26000;i++){
      const x=rnd()*1000,y=200+rnd()*420; const ins=sh.in(x,y);
      if(!ins&&sh.hole&&sh.hole(x,y))continue;
      const dx=Math.abs(x-cx)/500, dy=Math.abs(y-420)/230; const fall=Math.max(0,1-Math.sqrt(dx*dx*.9+dy*dy*1.4));
      if(!ins && rnd()>fall*.78) continue;
      const r=ins?(2.6+rnd()*3.2):(1.2+fall*2.6*rnd()+rnd()*.8);
      s+=dot(x,y,r,x<cx?'#2a2a2a':acc,ins?1:(.45+fall*.5));
    }
    svg.innerHTML=s;
  };
  // 뒤표지 후광(상징 없이 점만)
  window.drawHalo=function(svg,acc){
    let seed=11; const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
    let s='';
    for(let i=0;i<9000;i++){
      const x=rnd()*1000,y=200+rnd()*420;
      const dx=Math.abs(x-cx)/500, dy=Math.abs(y-420)/230; const fall=Math.max(0,1-Math.sqrt(dx*dx*.9+dy*dy*1.4));
      if(rnd()>fall*.78) continue;
      s+=dot(x,y,1.2+fall*2.6*rnd()+rnd()*.8,x<cx?'#2a2a2a':acc,.45+fall*.5);
    }
    svg.innerHTML=s;
  };
  window.SYMBOL_NAMES=Object.keys(S);
})();
