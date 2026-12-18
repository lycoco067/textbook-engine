#!/usr/bin/env python3
"""plan.json 하나로 소스 리스트 이미지 + 권별 목차 PDF(권당 1쪽) + 목차편성 MD를 만든다.

사용: python3 build_board.py <책폴더>/plan.json      (출력은 plan.json 옆에)

plan.json 형식
{
  "series": "육체구원과 에덴의 회복",
  "pages_per_hour": 13.5,                 # 영상 1시간 ≈ 교재 13.5쪽 (종교개혁 18.4h→248쪽 실측)
  "lists": [ {"file": "02_유튜브_47편.png", "title": "유튜브", "sub": "설명 한 줄",
              "items": [{"t": "제목", "tag": "회원", "meta": "1:09:19"}]} ],
  "books": [ {"vol": "1권", "name": "새언약", "sub": "육체구원의 근거", "extra_pages": 0,
              "sections": [ {"name": "새언약", "items": [{"t": "제목", "tag": "", "meta": "0:52:18", "dur": "0:52:18"}]} ]} ]
}
dur가 있는 항목만 분량 계산에 들어간다(녹음은 extra_pages로 쪽수를 직접 더한다).
"""
import json, sys, html, os
from playwright.sync_api import sync_playwright

plan_path = sys.argv[1]; root = os.path.dirname(os.path.abspath(plan_path))
P = json.load(open(plan_path))
pph = P.get('pages_per_hour', 13.5)
def sec(d):
    p = list(map(int, d.split(':'))); return p[0]*3600+p[1]*60+p[2] if len(p) == 3 else p[0]*60+p[1]
E = html.escape
GOLD = '#b8944a'

css_list = f"""body{{margin:0;font-family:'Apple SD Gothic Neo',sans-serif;color:#1a1a1a;background:#fff}}.w{{width:1000px;padding:36px 40px}}
h1{{font-size:28px;margin:0 0 4px}}h1 b{{color:{GOLD}}}.s{{color:#666;font-size:14px;margin-bottom:18px}}
table{{border-collapse:collapse;width:100%;font-size:15px}}td{{border-bottom:1px solid #e5e5e5;padding:7px 6px}}
td.n{{color:#999;width:28px}}td.m{{color:#666;white-space:nowrap;font-size:13px}}td.x{{color:{GOLD};white-space:nowrap;font-size:12px}}"""
css_book = f"""@page{{size:A4;margin:16mm}}body{{font-family:'Apple SD Gothic Neo',sans-serif;color:#1a1a1a;margin:0}}
.p{{page-break-after:always}}.p:last-child{{page-break-after:auto}}.v{{color:{GOLD};font-size:14px;font-weight:700}}
h1{{font-size:30px;margin:2px 0}}.s{{color:#666;font-size:13px;margin-bottom:14px}}
h2{{font-size:15px;margin:16px 0 6px;padding-bottom:4px;border-bottom:1.5px solid #1a1a1a}}h2 b{{color:{GOLD}}}
table{{border-collapse:collapse;width:100%;font-size:11px}}td{{padding:4px;border-bottom:1px solid #eee}}
td.n{{color:#999;width:20px}}td.m{{color:#777;white-space:nowrap;text-align:right}}td.x{{color:{GOLD};white-space:nowrap;font-size:10px}}"""
row = lambda i, it: f"<tr><td class=n>{i}</td><td>{E(it['t'])}</td><td class=x>{E(it.get('tag',''))}</td><td class=m>{E(it.get('meta',''))}</td></tr>"

pages, md, summary = [], [f"# {P['series']} — 목차 편성", ""], []
for b in P['books']:
    n = 0; s = 0; body = ''; mdb = []
    for st in b['sections']:
        its = st['items']; n += len(its)
        s += sum(sec(it['dur']) for it in its if it.get('dur'))
        body += f"<h2>{E(st['name'])} <b>{len(its)}편</b></h2><table>{''.join(row(i, it) for i, it in enumerate(its, 1))}</table>"
        mdb += [f"### {st['name']} ({len(its)}편)", ""] + [f"{i}. {it['t']}" + (f"  ({it.get('tag') or ''}{' · ' if it.get('tag') else ''}{it.get('meta','')})" if it.get('meta') or it.get('tag') else '') for i, it in enumerate(its, 1)] + [""]
    pg = round(s/3600*pph) + b.get('extra_pages', 0)
    summary.append(f"{b['vol']} {b['name']} {n}편 약 {pg}쪽")
    pages.append(f"<div class=p><div class=v>{E(P['series'])} · {b['vol']}</div><h1>{E(b['name'])} <span style='color:{GOLD}'>{n}편</span></h1><div class=s>{E(b.get('sub',''))} · 약 {pg}쪽</div>{body}</div>")
    md += [f"## {b['vol']} {b['name']} ({n}편, 약 {pg}쪽)", ""] + mdb
open(os.path.join(root, '01_목차편성.md'), 'w').write('\n'.join(md) + '\n')

with sync_playwright() as p:
    br = p.chromium.launch(headless=True)
    pg = br.new_page(viewport={'width': 1080, 'height': 600}, device_scale_factor=2)
    for L in P.get('lists', []):
        h = f"<html><head><meta charset=utf-8><style>{css_list}</style></head><body><div class=w><h1>{E(P['series'])} · {E(L['title'])} <b>{len(L['items'])}편</b></h1><div class=s>{E(L.get('sub',''))}</div><table>{''.join(row(i, it) for i, it in enumerate(L['items'], 1))}</table></div></body></html>"
        pg.set_content(h); pg.locator('.w').screenshot(path=os.path.join(root, L['file']))
    pg.set_content(f"<html><head><meta charset=utf-8><style>{css_book}</style></head><body>{''.join(pages)}</body></html>")
    pdf = os.path.join(root, f"04_목차_{len(P['books'])}권.pdf"); pg.pdf(path=pdf, format='A4', print_background=True)
    br.close()
print('\n'.join(summary)); print('→', pdf)
