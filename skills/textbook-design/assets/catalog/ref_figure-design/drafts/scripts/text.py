# 견본 장(CHAPTER_MD) 본문을 교재 빌드(render_bw.py)와 같은 규칙으로 HTML 블록 목록으로 만든다. 원본 md 는 읽기만.
import os, re, subprocess
from bs4 import BeautifulSoup
CH = os.environ.get('CHAPTER_MD', 'claudedocs/예시책/chapters/11_예시장.md')   # 환경변수 CHAPTER_MD
BIBLE = ('창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|'
         '마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계')
REF = re.compile(r'(?<![가-힣A-Za-z])((?:' + BIBLE + r')\s?\d+(?::\d+(?:\s?[-~–,]\s?\d+(?::\d+)?)*|장(?:\s?\d+(?:\s?[-~–,]\s?\d+)*절)?))')

def mark_refs(text):
    out, in_yaml, in_code = [], False, False
    for i, l in enumerate(text.split('\n')):
        if l.strip() == '---' and (i == 0 or in_yaml):
            in_yaml = not in_yaml; out.append(l); continue
        if l.lstrip().startswith(('```', '~~~')):
            in_code = not in_code; out.append(l); continue
        if in_yaml or in_code or l.lstrip().startswith(('![', '<')):
            out.append(l); continue
        l = REF.sub(r'<em class="ref">\1</em>', l)
        l = re.sub(r'\(([^()]*<em class="ref">[^()]*)\)([,.?]?)', r'<span class="rw">(\1)\2</span>', l)
        out.append(l)
    return '\n'.join(out)

def blocks():
    md = mark_refs(open(CH).read())
    h = subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html5', '--wrap=preserve'], input=md, capture_output=True, text=True, check=True).stdout
    h = re.sub(r'<strong>([^<]*?)</strong>', lambda m: ' '.join(f'<strong>{w}</strong>' for w in m.group(1).split(' ')) if ' ' in m.group(1) else m.group(0), h)
    h = re.sub(r'<h2([^>]*)>(\d+)\.\s+', r'<h2\1><span class="hn">\2</span>', h)
    soup = BeautifulSoup(h, 'html.parser')
    return [str(e) for e in soup.children if getattr(e, 'name', None)]

if __name__ == '__main__':
    for i, b in enumerate(blocks()[:40]):
        print(i, re.sub(r'<[^>]+>', '', b)[:70].replace('\n', ' '))
