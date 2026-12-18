import html, re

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

