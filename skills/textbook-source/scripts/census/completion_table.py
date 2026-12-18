#!/usr/bin/env python3
"""영상 686편이 각각 어디서 본문만 PDF가 됐는지, 안 됐으면 왜인지 한 표로. 사용: CENSUS_DIR=<전수표 폴더> python3 completion_table.py"""
import csv, glob, os, re
HERE = os.path.abspath(os.environ.get('CENSUS_DIR', 'claudedocs/영상교재/refs')); BASE = os.path.dirname(HERE); CD = os.path.abspath(os.environ.get('CLAUDEDOCS', 'claudedocs'))
rows = list(csv.DictReader(open(f'{HERE}/영상_전수표.tsv', encoding='utf-8'), delimiter='\t'))
reg = {l.split('\t')[2]: l.split('\t')[:2] for l in open(f'{HERE}/집필표.tsv', encoding='utf-8').read().splitlines()[1:]}
excl = {}
for l in open(f'{HERE}/제외.txt', encoding='utf-8'):
    if l.strip():
        p = l.rstrip('\n').split('\t'); excl[p[0].strip()] = p[1] if len(p) > 1 else '책과 같은 강의'
skip = {}
for l in open(f'{HERE}/건너뜀.tsv', encoding='utf-8'):
    v, ch, why = l.rstrip('\n').split('\t'); skip.setdefault((v, f'{int(ch):02d}'), []).append(why)
sfail = {l.split('\t')[0]: l.rstrip('\n').split('\t')[-1] for l in open(f'{HERE}/스튜디오_실패.txt', encoding='utf-8') if l.strip()}
def pdf_of_ref(text):
    # 사유 문자열에서 같은 강의가 실린 장을 찾아 그 본문만 PDF 경로를 돌려준다
    m = re.search(r'([^\s(]+?)/chapters/(\d\d)_[^\s]*\.md', text)
    if m:
        g = glob.glob(f'{CD}/{m.group(1)}/_본문만/{m.group(2)}_*.pdf')
        if g: return g[0]
    m = re.search(r'([1-5])권 (\d+)장', text)
    if m:
        g = glob.glob(f'{BASE}/{m.group(1)}권/_본문만/{int(m.group(2)):02d}_*.pdf')
        if g: return g[0]
    m = re.match(r'(\S+?) (\d+)장', text)
    if m:
        g = glob.glob(f'{CD}/{m.group(1)}/_본문만/{int(m.group(2)):02d}_*.pdf')
        if g: return g[0]
    return None
out, cnt = [], {}
for r in rows:
    vid = r['영상ID']; st = ''; where = ''
    if r['할일'] == '렌더만':
        pdfs = []
        for path in filter(None, r['장원고'].split(';')):
            md = f'{CD}/{path.split("claudedocs/", 1)[1]}'
            pdf = os.path.join(os.path.dirname(os.path.dirname(md)), '_본문만', os.path.basename(md)[:-3] + '.pdf')
            if os.path.exists(pdf): pdfs.append(pdf.split('claudedocs/', 1)[1])
        st, where = ('PDF', ';'.join(pdfs)) if pdfs else ('PDF 없음', r['장원고'])
    elif r['할일'] == '중복제외':
        st, where = '같은 강의(다른 영상으로 책에 있음)', r['같은강의']
        other = next((x for x in rows if x['영상ID'] in r['같은강의'] and x['할일'] == '렌더만'), None)
        if other:
            md = f'{CD}/{other["장원고"].split(";")[0].split("claudedocs/", 1)[1]}'
            pdf = os.path.join(os.path.dirname(os.path.dirname(md)), '_본문만', os.path.basename(md)[:-3] + '.pdf')
            if os.path.exists(pdf): st, where = 'PDF(같은 강의)', pdf.split('claudedocs/', 1)[1]
    elif vid in reg:
        v, nn = reg[vid]; nn = f'{int(nn):02d}'
        pdf = glob.glob(f'{BASE}/{v}권/_본문만/{nn}_*.pdf')
        why = [w for w in skip.get((v, nn), []) if w.startswith('건너뜀')]
        if pdf: st, where = 'PDF', pdf[0].split('claudedocs/', 1)[1]
        elif why and '같은 강의' in why[0] and pdf_of_ref(why[0]): st, where = 'PDF(같은 강의)', pdf_of_ref(why[0]).split('claudedocs/', 1)[1]
        elif why: st, where = '건너뜀', why[0]
        else: st, where = 'PDF 없음', f'{v}권 {nn}장'
    elif vid in excl:
        st, where = '같은 강의(이미 책에 있음)', excl[vid]
        if pdf_of_ref(excl[vid]): st, where = 'PDF(같은 강의)', pdf_of_ref(excl[vid]).split('claudedocs/', 1)[1]
    elif vid in sfail:
        st, where = '자막 없음', sfail[vid]
    else:
        st, where = '미처리', ''
    cnt[st] = cnt.get(st, 0) + 1
    out.append([r['번호'], vid, r['제목'], st, where])
with open(f'{HERE}/완료표.tsv', 'w', encoding='utf-8') as f:
    f.write('번호\t영상ID\t제목\t상태\t본문PDF·사유\n'); f.writelines('\t'.join(x) + '\n' for x in out)
print(len(out), cnt)
