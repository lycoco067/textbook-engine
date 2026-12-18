#!/usr/bin/env python3
"""원어 어원 그림: 동그라미(스트롱 번호·음역·원어) + 돼지꼬리 화살표로 위에서 아래로 내려가는 흑백 그림.
사용: python3 etym_figure.py spec.json --png out.png [--svg out.svg] [--pdf out.pdf]
spec.json = {"nodes":[{"id":"a","num":"3600","word":"오뒤나오","greek":"ὀδυνάω","meaning":"고통스러워하다"},
                      {"id":"b","parent":"a",...}, ...]}
- parent 없는 노드가 맨 위. 같은 깊이에 하나면 가운데 줄(뜻은 오른쪽), 둘 이상이면 가로로 벌리고 뜻은 아래.
승인본: 2026-12-07 『1·2차 의인과 악인 부활』 오뒤나오 어원(사용자 손그림 IMG_7975 → 시안 승인).
"""
import json, math, sys, argparse, subprocess

W, R, GAP, TOP, CX = 960, 92, 300, 150, 330

def esc(s): return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def layout(nodes):
    by = {n['id']: n for n in nodes}
    def depth(n): return 0 if not n.get('parent') else depth(by[n['parent']]) + 1
    levels = {}
    for n in nodes: levels.setdefault(depth(n), []).append(n)
    for d, ns in levels.items():
        y = TOP + GAP * d
        if len(ns) == 1:
            ns[0].update(x=CX, y=y, below=False)
        else:
            y -= 10
            lo, hi = 200, W - 320 if len(ns) == 2 else W - 160
            for i, n in enumerate(ns):
                n.update(x=lo + (hi - lo) * i / (len(ns) - 1), y=y, below=True)
    last = max(levels)
    H = levels[last][0]['y'] + R + (88 if any(n['below'] for n in levels[last]) else 60)
    return by, H

def pig(a, b):
    ang = math.atan2(b['y'] - a['y'], b['x'] - a['x']); d = math.hypot(b['x'] - a['x'], b['y'] - a['y'])
    sx, sy = a['x'] + R * math.cos(ang), a['y'] + R * math.sin(ang)
    L = d - 2 * R - 8; m = L / 2
    p = f'M0,0 L{L:.0f},0'   # 곧은 화살표(2026-12-08 사용자 "돼지 꼬리 말고, 걍 그냥 화살표로")
    return (f'<path d="{p}" transform="translate({sx:.1f},{sy:.1f}) rotate({math.degrees(ang):.2f})" '
            'fill="none" stroke="#333333" stroke-width="4" stroke-linecap="round" marker-end="url(#ah)"/>')

def svg(spec):
    nodes = [dict(n) for n in spec['nodes']]
    by, H = layout(nodes)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="#ffffff" stroke="#444444" stroke-width="8"/>',
         '<defs><marker id="ah" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" refX="16" refY="9" orient="auto">'
         '<path d="M0,0 L18,9 L0,18 z" fill="#333333"/></marker></defs>',
         '<g font-family="\'Apple SD Gothic Neo\',sans-serif" font-weight="700">']
    for n in nodes:
        if n.get('parent'): o.append(pig(by[n['parent']], n))
    for n in nodes:
        x, y = n['x'], n['y']
        o.append(f'<circle cx="{x:.0f}" cy="{y}" r="{R}" fill="#ffffff" stroke="#000000" stroke-width="4"/>')
        if n.get('num'): o.append(f'<text x="{x:.0f}" y="{y-36}" font-size="20" fill="#666666" text-anchor="middle">{esc(n["num"])}</text>')
        fs = 34 if len(n['word']) <= 4 else 28 if len(n['word']) <= 5 else 24
        o.append(f'<text x="{x:.0f}" y="{y+8}" font-size="{fs}" fill="#000000" text-anchor="middle">{esc(n["word"])}</text>')
        if n.get('greek'): o.append(f'<text x="{x:.0f}" y="{y+44}" font-size="22" fill="#333333" text-anchor="middle">{esc(n["greek"])}</text>')
        if n.get('meaning'):
            if n['below']: o.append(f'<text x="{x:.0f}" y="{y+R+48}" font-size="28" fill="#000000" text-anchor="middle">{esc(n["meaning"])}</text>')
            else: o.append(f'<text x="{x+R+40:.0f}" y="{y+11}" font-size="30" fill="#000000">{esc(n["meaning"])}</text>')
    o.append('</g></svg>')
    return '\n'.join(o)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('--png'); ap.add_argument('--svg'); ap.add_argument('--pdf')
    a = ap.parse_args()
    s = svg(json.load(open(a.spec)))
    tmp = a.svg or (a.png or a.pdf) + '.svg'
    open(tmp, 'w').write(s)
    if a.png: subprocess.run(['rsvg-convert', '-w', '1400', tmp, '-o', a.png], check=True)
    if a.pdf: subprocess.run(['rsvg-convert', '-f', 'pdf', tmp, '-o', a.pdf], check=True)
    if not a.svg: import os; os.remove(tmp)
    print('ok', a.png or '', a.pdf or '')
