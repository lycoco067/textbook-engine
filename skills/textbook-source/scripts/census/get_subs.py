#!/usr/bin/env python3
"""전사필요 영상의 유튜브 자동자막(ko)을 받아 롤링 겹침을 걷어 stt/<ID>.txt 로 쓴다. 이미 있으면 건너뛴다."""
import csv, html, os, re, subprocess, sys, time
HERE = os.path.abspath(os.environ.get('CENSUS_DIR', 'claudedocs/영상교재/refs')); BASE = os.path.dirname(HERE)
VTT, STT = f'{BASE}/_vtt', f'{BASE}/stt'

def clean(vtt):
    out, last = [], ''
    for line in open(vtt, encoding='utf-8'):
        line = line.strip()
        if not line or '-->' in line or line.startswith(('WEBVTT', 'Kind:', 'Language:', 'NOTE')) or re.fullmatch(r'\d+', line):
            continue
        line = html.unescape(re.sub(r'<[^>]+>', '', line)).replace('>>', ' ').strip()
        if not line or line == last or (out and out[-1].endswith(line)):
            continue
        out.append(line); last = line
    text = ' '.join(out)
    return re.sub(r'\s+', ' ', text)

rows = [r for r in csv.DictReader(open(f'{HERE}/영상_전수표.tsv', encoding='utf-8'), delimiter='\t') if r['할일'] == '전사필요']
K, N = map(int, os.environ.get('SHARD', '0/1').split('/'))
for i, r in enumerate(rows, 1):
    if i % N != K:
        continue
    vid = r['영상ID']; dst = f'{STT}/{vid}.txt'
    if os.path.exists(dst):
        continue
    for attempt in range(2):
        p = subprocess.run(['yt-dlp', '--skip-download', '--write-auto-subs', '--write-subs', '--sub-langs', 'ko', '--sub-format', 'vtt', *(['--cookies-from-browser', os.environ['COOKIES']] if os.environ.get('COOKIES') else []),
                            '-o', f'{VTT}/%(id)s.%(ext)s', f'https://www.youtube.com/watch?v={vid}'], capture_output=True, text=True)
        v = f'{VTT}/{vid}.ko.vtt'
        if os.path.exists(v):
            t = clean(v); open(dst, 'w', encoding='utf-8').write(t)
            print(f'{i}/{len(rows)} OK {vid} {len(t)}자', flush=True); break
        time.sleep(20)
    else:
        print(f'{i}/{len(rows)} FAIL {vid} {(p.stderr.strip().splitlines() or ["?"])[-1][:120]}', flush=True)
    time.sleep(3)
print('SUBSDONE')
