# 흑백·고딕 인쇄본 빌드 — 세 권(계시록·종말론·구원론)이 같은 CSS·같은 도표 규칙을 쓴다.
# 원본 챕터·원본 PDF는 건드리지 않고 <책>/_흑백고딕/ 에만 쓴다.
# 사용: python3 make_book.py 계시록 [종말론 구원론 ...]
# book.conf 가 있는 책(마귀론·종교개혁·새 책)은 여기 말고 엔진 기본 모드로 뽑는다:
#   BOOK_ROOT=<책> bash .claude/skills/textbook-render/scripts/render_book.sh   (흑백 기본, 컬러는 끝에 color)
import glob, html, os, re, subprocess, sys
from PIL import Image
from pypdf import PdfReader, PdfWriter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gothic

D = 'claudedocs'
HERE = D + '/textbook/흑백고딕'
WEASY = 'weasyprint'
CSS = HERE + '/style_bw-gothic.css'

BOOKS = {
    '계시록': dict(chapters=lambda r: sorted(glob.glob(r + '/chapters/[0-2][0-9]_*.md')),
                unit='장', cover='요한계시록_교재_표지포함_통합.pdf', out='요한계시록', epilogue=True,
                # 부 = (시작 장, 제목). 목차에 부 머리를 세우고, 사이드 인덱스 탭 위치를 가른다.
                parts=[(1, '구도'), (3, '두증인과 마귀'), (7, '흰옷과 어린양의 피'),
                       (11, '측량과 경점'), (15, '다시 보는 계시록'), (20, '절기와 귀신의 영')]),
    '종말론': dict(chapters=lambda r: sorted(f for f in glob.glob(r + '/chapters/[0-2][0-9]_*.md') if '연설문' not in f),
                unit='강', cover='종말론_교재_표지포함_통합.pdf', out='종말론', epilogue=True,
                parts=[(1, '영생길과 깨어 있음'), (4, '두증인'), (9, '전쟁과 두 복음'),
                       (13, '복과 저주의 나라·장자'), (18, '개혁과 말세'), (23, '두증인의 권세')]),
    # 마귀론은 목차.md 가 부 머리(## 제N부 · 제목 — 부제 (N장)) + 표 행(| 장 | 제목 | …) 형식이다.
    # 부 구성은 여기 적지 않고 목차.md 에서 읽는다(toc_parts). 두 벌로 두면 갈린다.
    '마귀론': dict(chapters=lambda r: sorted(glob.glob(r + '/chapters/[0-3][0-9]_*.md')),
                unit='장', cover='마귀론_교재_표지포함_통합.pdf', out='마귀론', toc_parts=True, epilogue=True),
    # 구원론은 2026-11-05 손교정 때 종합본을 강별 chapters/ 로 갈랐다(손교정 도구가 장 파일 단위로 돈다).
    '구원론': dict(chapters=lambda r: sorted(glob.glob(r + '/chapters/[0-2][0-9]_*.md')),
                unit='강', cover='pdf/구원론_완성본.pdf', out='구원론', epilogue=True,
                parts=[(1, '칭의와 미래형 천국'), (4, '구원의 길'), (10, '복음과 설계도'),
                       (13, '경륜과 생명나무'), (17, '심판·회개·구속사'), (21, '교회와 종말')]),
}

# 칠판 색 → 흰 바탕 흑백. 밝은 분필은 검정, 색 분필은 진한 회색, 칠판에 깔린 어두운 면은 옅은 회색.
COLOR = {'#21302a': '#ffffff', '#3c5347': '#444444', '#2c3f37': '#eeeeee', '#3a3320': '#eeeeee', '#3a2626': '#eeeeee',
         '#f5f3e9': '#000000', '#ffffff': '#000000', '#cfe0d6': '#1a1a1a', '#9fb3a8': '#444444', '#7f968b': '#555555', '#6f8378': '#555555',
         '#ffd479': '#333333', '#ffe7b0': '#444444', '#ffe7a8': '#444444', '#ffe6a8': '#444444', '#ffb877': '#444444', '#cdb87e': '#555555',
         '#ff6b6b': '#555555', '#ffb3b3': '#666666', '#ff9d9d': '#666666', '#5a3c3c': '#666666'}

BIBLE = ('창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|'
         '마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계')
REF = re.compile(r'(?<![가-힣A-Za-z])((?:' + BIBLE + r')\s?\d+(?::\d+(?:\s?[-~–,]\s?\d+(?::\d+)?)*|장(?:\s?\d+(?:\s?[-~–,]\s?\d+)*절)?))')


def mark_refs(text):
    """성경 장절만 <em class="ref"> 로 감싼다 (CSS 에서 기울임). 프런트매터·이미지·HTML 줄은 건너뛴다."""
    out, in_yaml, in_code = [], False, False
    for i, l in enumerate(text.split('\n')):
        if l.strip() == '---' and (i == 0 or in_yaml):
            in_yaml = not in_yaml; out.append(l); continue
        if l.lstrip().startswith(('```', '~~~')):  # 코드 박스 안은 HTML 로 안 풀려 태그가 글자로 찍힌다
            in_code = not in_code; out.append(l); continue
        if in_yaml or in_code or l.lstrip().startswith(('![', '<')):
            out.append(l); continue
        out.append(REF.sub(r'<em class="ref">\1</em>', l))
    return '\n'.join(out)


def recolor(src_svg, dst_svg):
    s = open(src_svg).read()
    s = re.sub(r'<g opacity="0\.06" fill="#ffffff">.*?</g>', '', s, flags=re.S)   # 분필 가루 무늬
    s = re.sub(r'#[0-9a-fA-F]{6}\b', lambda m: COLOR.get(m.group(0).lower(), m.group(0)), s)
    s = re.sub(r'opacity="(0?\.\d+)"', lambda m: 'opacity="%s"' % max(float(m.group(1)), 0.6), s)
    left = {x.lower() for x in re.findall(r'#[0-9a-fA-F]{6}\b', s)} - set(COLOR.values())
    if left:
        print('  ! 색 매핑 없음', os.path.basename(src_svg), left)
    open(dst_svg, 'w').write(s)


def toc_md_parts(root):
    """목차.md 의 부 머리·표 행에서 [(시작 장, 부 제목)] 과 [(장, 제목)] 을 뽑는다."""
    parts, items = [], []
    for line in open(f'{root}/목차.md', encoding='utf-8'):
        m = re.match(r'^## 제\d+부 · (.+?) — ', line)
        if m:
            parts.append([None, m.group(1)]); continue
        m = re.match(r'^\| (\d+) \| (.+?) \|', line)
        if m and parts:
            if parts[-1][0] is None:
                parts[-1][0] = int(m.group(1))
            items.append((m.group(1), m.group(2)))
    return [tuple(p) for p in parts], items


def build(book):
    cfg = BOOKS[book]
    root = f'{D}/{book}'
    if cfg.get('toc_parts'):
        cfg = dict(cfg, parts=toc_md_parts(root)[0])
    work = f'{root}/_흑백고딕'
    for d in ('svg_bw', 'svg_gothic', 'assets_gray'):
        os.makedirs(f'{work}/{d}', exist_ok=True)
    chapters = cfg['chapters'](root)

    # 1) 도표: 원본 SVG → 흑백 → 고딕
    refs = set()
    for f in chapters:
        refs |= set(re.findall(r'\]\(\.\./assets/([^)]+\.png)\)', open(f).read()))
    names = []
    for r in sorted(refs):
        svg = f'{root}/assets/{r[:-4]}.svg'
        if os.path.exists(svg):
            recolor(svg, f'{work}/svg_bw/{r[:-4]}.svg'); names.append(r[:-4])
        else:  # SVG 없는 그림은 흑백으로만
            Image.open(f'{root}/assets/{r}').convert('L').save(f'{work}/assets_gray/{r}')
    if names:
        gothic.render(work, names)

    # 2) 본문
    parts = [mark_refs(open(f).read().replace('](../assets/', f']({work}/assets_gray/')) for f in chapters]
    book_parts = cfg.get('parts')
    if book_parts:
        # 장 첫머리에 빈 .part-tab 을 둔다 — tabs.css 가 running element 로 오른쪽 여백에 건다.
        # 장 번호는 data-ch 로만 넘긴다(텍스트로 넣으면 본문에 숫자가 드러난다).
        def part_of(n):
            return max(i for i, (first, _) in enumerate(book_parts, 1) if first <= n)
        # 장 제목(h1) 바로 앞에 꽂는다. 구원론처럼 한 파일에 여러 강이 든 책도 같은 규칙으로 된다.
        head = re.compile(r'^# 제(\d+)' + cfg['unit'] + r'\b', re.M)
        parts = [head.sub(lambda m: f'<div class="part-tab part-tab-{part_of(int(m.group(1)))}" data-ch="{m.group(1)}"></div>\n\n'
                          + m.group(0), t) for t in parts]
    md = '\n\n<div style="page-break-before: always;"></div>\n\n'.join(parts)
    open(f'{work}/body.md', 'w').write(md)
    extra_css = ['-c', HERE + '/tabs.css'] if book_parts else []
    subprocess.run(['pandoc', f'{work}/body.md', '-f', 'markdown', '-t', 'html5', '-s', '-c', CSS, *extra_css, '--embed-resources',
                    '--resource-path', f'{root}/md:{root}/chapters:{root}', '--metadata', 'title=', '-o', f'{work}/body.html'], check=True)
    body = f'{work}/{cfg["out"]}_본문_흑백고딕.pdf'
    subprocess.run([WEASY, '-e', 'utf-8', f'{work}/body.html', body], check=True, capture_output=True)
    for f in ('body.md', 'body.html'):
        os.remove(f'{work}/{f}')

    # 3) 목차: 목차.md 제목 + 본문에 실제로 찍힌 쪽번호
    unit = cfg['unit']
    items = (toc_md_parts(root)[1] if cfg.get('toc_parts')
             else re.findall(r'\*\*제(\d+)' + unit + r' · (.+?)\*\*', open(f'{root}/목차.md').read()))
    rd = PdfReader(body); starts = {}
    for i in range(1, len(rd.pages) + 1):
        t = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-layout', body, '-'], capture_output=True, text=True).stdout
        L = [l.strip() for l in t.splitlines() if l.strip()]
        for l in L[:3]:
            m = re.match(r'제\s*(\d+)\s*' + unit + r'\s*·', l)
            if m and int(m.group(1)) not in starts:
                starts[int(m.group(1))] = L[-1]
    assert len(starts) == len(items), (book, len(starts), len(items))
    def row(k, t):
        return f"<tr><td class='n'>{k}</td><td class='t'>{html.escape(t)}</td><td class='pg'>{starts[int(k)]}</td></tr>\n"
    if book_parts:
        bounds = [first for first, _ in book_parts] + [10 ** 6]
        toc = '<style>td { padding: 2px 4px; } .part { margin-top: 8px; } .parthead { margin-bottom: 2px; }</style>\n'  # 부 머리가 늘어난 만큼 행을 좁혀 한 면에 담는다
        for i, (first, title) in enumerate(book_parts):
            rows = ''.join(row(k, t) for k, t in items if first <= int(k) < bounds[i + 1])
            toc += (f"<div class='part'><div class='parthead'><span class='pno'>제{i + 1}부</span>"
                    f"<span class='ptitle'>{html.escape(title)}</span></div><table>\n{rows}</table></div>\n")
    else:
        toc = '<table>\n' + ''.join(row(k, t) for k, t in items) + '</table>\n'
    open(f'{work}/목차.html', 'w').write(open(HERE + '/toc_head.html').read() + toc + '</body></html>')
    subprocess.run([WEASY, f'{work}/목차.html', f'{work}/목차.pdf'], check=True, capture_output=True)

    # 4) 합본: 표지 + 공통 머리말 + 목차 + 본문
    w = PdfWriter()
    w.add_page(PdfReader(f'{root}/{cfg["cover"]}').pages[0])
    for p in PdfReader(D + '/common-preface/preface.pdf').pages: w.add_page(p)
    for p in PdfReader(f'{work}/목차.pdf').pages: w.add_page(p)
    for p in rd.pages: w.add_page(p)
    if cfg.get('epilogue'):  # 공통 맺음말(본문 1면 + 뒷장 1면) — common-backmatter/epilogue.html 에서 렌더한 것
        for p in PdfReader(D + '/common-backmatter/epilogue.pdf').pages: w.add_page(p)
    out = f'{work}/{cfg["out"]}_교재_흑백고딕_통합.pdf'
    w.write(out)
    print(book, '합본', len(w.pages), '쪽 →', out)
    return out


if __name__ == '__main__':
    for b in sys.argv[1:]:
        build(b)
