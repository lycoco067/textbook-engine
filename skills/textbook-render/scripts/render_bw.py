#!/usr/bin/env python3
"""흑백·고딕 인쇄본 통합 빌드 — render_book.sh 의 기본 모드(MODE=bw).

완성본 4권(계시록·종말론·구원론·마귀론, claudedocs/<책>/_흑백고딕/)과 같은 규격으로 뽑는다:
  표지(컬러 그대로, cover.html 렌더) → 공통 머리말(BW_PREFACE, 3면) → 부별 목차 → 본문 → 공통 맺음말(BW_EPILOGUE, 2면)
  (2026-12-06) <책>/머리말맺음말_시안/ 이 있으면 책별 머리말·맺음말, textbook-spread JSON 에 이 책이 있으면 승인된 앞표지가 기본이다.
본문은 굵은 고딕·머리말 없음·쪽번호 1부터, 칠판 도표는 흰 바탕 흑백 + 고딕 글자로 다시 그린다,
성경 장절은 기울임, 본문 모든 쪽 바깥 여백에 회색 사이드 탭(T1: 홀수 쪽 오른쪽·짝수 쪽 왼쪽, 제N부 = 위에서 N번째 칸, 안에 장 번호).
디자인 기준은 카탈로그 보드(.claude/skills/textbook-design/SKILL.md 「확정 규격」). 키가 없으면 그 규격값이 기본(STD_DEFAULTS),
book.conf 에 KEY="" 로 적어야 끈다(2026-11-30 — 키 빠진 book.conf 로 뽑은 녹음 설교 샘플이 규격과 달랐다).
장 제목 아래 제사(성구 epigraph)는 규격상 그리지 않는다(md 는 그대로, BW_EPIGRAPH="1" 이면 예전처럼 그린다).
본문 1쪽·맺음말·뒷장은 오른쪽(홀수 쪽)에서 시작한다(보드 6·7줄).
부 속표지·장 첫 쪽 디자인·본문 꾸미기(보드 2~4줄)는 이 엔진이 만들지 않는다 — textbook-design 디자인 패스 몫.
강의 원본 목록은 흑백본에 넣지 않는다.

원본 챕터·assets 는 건드리지 않고 $BOOK_ROOT/_흑백고딕/ 에만 쓴다.
원래 .claude/skills/textbook-render/scripts/bw/make_book.py 였다 — 그 파일은 book.conf 없는 옛 세 권용으로 남아 있다.
    BOOK_ROOT=/path/to/book python3 render_bw.py
"""
import glob
import glyph_guard
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf as _conf  # noqa: E402
import bw_gothic  # noqa: E402
import make_bw_backmatter as bwm  # noqa: E402
import verse_designs  # noqa: E402

# 디자인 규격(textbook-design 확정 규격)이 요구하는 스위치 — book.conf 에 키가 없으면 켠다. 끄려면 KEY="".
STD_DEFAULTS = {'VERSE_DESIGN': 'rotate',      # 말씀 블록 전부 디자인
                'BW_HALFTITLE': '1',           # 표지 → 백지 → 반표제지 (보드 6줄, 2026-10-30 확정)
                'BW_TITLE_KEEPWORDS': '1',     # 제목은 어절 단위 줄바꿈
                'BW_NO_WIDOW': '1',            # 문단 끝 한 글자 떨어짐 막기
                'BW_GAP_FIX': '1',             # 띄어쓰기 벌어짐 막기 (50 R8-2)
                'BW_GAP_TRACK': '1'}           # 그래도 벌어진 줄이 남은 문단만 자간 ±0.01~0.05em (55 R8-2, 2026-12-07)


def conf(key, default=''):
    # 환경변수가 book.conf 보다 우선 — 장 하나만 본문 PDF로 뽑을 때(BW_BODY_ONLY·BW_ONLY·BW_WORK·BW_OUT_PDF) 책 설정을 안 건드리려고
    if key in os.environ:
        return os.environ[key]
    return _conf(key, STD_DEFAULTS.get(key, default))


SKILL_DIR = Path(__file__).parent
BW = SKILL_DIR.parent / 'assets' / 'bw'
WEASY = conf('WEASYPRINT') or 'weasyprint'
UNIT = '장'  # 엔진 책은 목차.md·장 제목 모두 「제N장」이다
# 완성본 4권이 같이 쓰는 머리말·맺음말. book.conf 에 키가 없으면 이걸 쓰고, ""로 두면 뺀다.
LMS = 'claudedocs'
# 책별 새 머리말·맺음말(<책>/머리말맺음말_시안/, 2026-12-05 승인) — 파일이 있으면 키 없이도 그걸 쓴다(2026-12-06 「항상 새걸로」).
# 머리말_시안(1면)이 머리말이면 오른쪽에서 시작(BW_PREFACE_RECTO 기본 켜짐). book.conf·환경변수 키가 있으면 그게 우선.
NEW_PREFACE = ROOT / '머리말맺음말_시안' / '머리말_시안.pdf'
NEW_EPILOGUE = ROOT / '머리말맺음말_시안' / '맺음말_시안.pdf'
PREFACE = conf('BW_PREFACE', str(NEW_PREFACE))
EPILOGUE = conf('BW_EPILOGUE', str(NEW_EPILOGUE))
for _k, _v in (('머리말', PREFACE), ('맺음말', EPILOGUE)):   # 엔진 책은 초고부터 그 책 머리말·맺음말이 들어간다(2026-12-18). 빼려면 book.conf에 ""
    if _v and not Path(_v).exists():
        sys.exit(f'[render_bw] {_k} PDF가 없다: {_v}\n  → guide/2_draft.md C-2: 머리말_취향.md + 장마다 「한눈에 보기」로 본문을 쓰고 textbook-preface build.py를 돌린다')
PREFACE_RECTO = conf('BW_PREFACE_RECTO', '1' if PREFACE and os.path.realpath(PREFACE) == os.path.realpath(NEW_PREFACE) else '')
# 승인된 앞표지(textbook-spread front_cover.py 가 만든 front_<slug>.pdf) — textbook-spread 책 JSON 의 book_pdfs 가 이 책 출력 PDF 를 가리키면 그걸 표지로
SPREAD_BOOKS = Path('.claude/skills/textbook-spread/assets/data/books')
SPREAD_FRONT = Path(os.environ['SPREAD_WORKDIR']) / 'out3' if os.environ.get('SPREAD_WORKDIR') else None  # textbook-spread 표지 작업 폴더(SPREAD_WORKDIR)의 out3


def _norm(p):
    return unicodedata.normalize('NFC', os.path.realpath(p))


def auto_cover(out):
    if SPREAD_FRONT is None:
        return ''
    for j in sorted(SPREAD_BOOKS.glob('*.json')):
        try:
            b = json.load(open(j))
        except (OSError, ValueError):
            continue
        if any(_norm(Path(LMS).parent / r) == _norm(out) for r in b.get('book_pdfs', [])):
            f = SPREAD_FRONT / f"front_{b.get('slug')}.pdf"
            if f.exists():
                return str(f)
    return ''
# 앞·뒷부속 쪽(보드 6·7줄). 키가 없거나 비면 예전 그대로(표지 → 머리말 → 목차 → 본문 → 맺음말) 나간다.
HALFTITLE = conf('BW_HALFTITLE')        # "1" 이면 표지 뒤 백지(앞면지) + 반표제지
GLOSSARY = conf('BW_GLOSSARY')          # BOOK_ROOT 기준 용어해설.json — 있으면 용어 해설 쪽
VERSE_INDEX = conf('BW_VERSE_INDEX')    # "1" 이면 성구 색인 쪽
APPENDIX = conf('BW_APPENDIX')          # BOOK_ROOT 기준 마크다운 — 있으면 본문 맨 끝(맺음말 앞)에 저자 정리 쪽으로 붙는다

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
        l = REF.sub(r'<em class="ref">\1</em>', l)
        # 장절이 든 괄호는 여는 괄호·닫는 괄호·뒤따르는 쉼표/마침표까지 한 덩어리로 묶어 줄·쪽 끝에서 끊기지 않게 한다
        # 괄호 안이 길면(장절 뒤에 인용구가 붙은 경우) 통째로 묶지 않는다 — 한 덩어리가 길면 앞줄이 양쪽 정렬로 쫙 벌어진다. 이때는 장절만 묶는다.
        def _rw(m):
            inner = m.group(1)
            if len(re.sub(r'<[^>]+>', '', inner)) <= (10 if conf('BW_GAP_FIX') else 24):   # BW_GAP_FIX: 긴 괄호는 안 묶어 윗줄이 안 벌어지게(구원론 2026-11-11)
                return f'<span class="rw">({inner}){m.group(2)}</span>'
            short = re.sub(r'(<em class="ref">[^<]*</em>)', r'<span class="rw">\1</span>', inner, count=1)
            return f'({short}){m.group(2)}'
        l = re.sub(r'\(([^()]*<em class="ref">[^()]*)\)([,.?]?)', _rw, l)
        out.append(l)
    return '\n'.join(out)


EPI = re.compile(r'^(# 제\d+' + '장' + r'\b[^\n]*\n)\s*\n((?:>[^\n]*\n)+)', re.M)


def drop_epigraph(text, name):
    """장 제목(# 제N장) 바로 아래 성구 블록(제사)을 뺀다 — 규격 「장 제목 아래 성구·장절 넣지 않는다」.
    그 성구가 장 본문 다른 곳에 없으면 빠지는 글이라 경고만 찍는다(md 는 그대로 둔다)."""
    if conf('BW_EPIGRAPH'):
        return text
    m = EPI.search(text)
    if not m:
        return text
    rest = text[:m.start()] + m.group(1) + '\n' + text[m.end():]
    body = re.sub(r'[\s"“”\'‘’*>—–-]', '', rest)
    lines = [l for l in m.group(2).splitlines() if not re.match(r'>\s*[—–-]', l)]
    words = re.sub(r'[\s"“”\'‘’*>—–-]', '', ''.join(lines))
    if words and words[:20] not in body:
        print(f'  ! 제사 성구가 본문에 없음(렌더에서 빠짐) — {name}')
    return rest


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
        m = re.match(r'^## 제\d+부 · (.+?)(?: — | \(\d+장\))', line)  # 부제 없는 부 머리도 받는다
        if m:
            parts.append([None, m.group(1)]); continue
        m = re.match(r'^\| (\d+) \| (.+?) \|', line)
        if m and parts:
            if parts[-1][0] is None:
                parts[-1][0] = int(m.group(1))
            items.append((m.group(1), m.group(2)))
    return [tuple(p) for p in parts], items


def bw_out_name():
    """BW_OUT_PDF 가 있으면 그대로. 없으면 OUT_PDF 의 「표지포함」을 「흑백고딕」으로 바꾼다
    (마귀론_교재_표지포함_통합.pdf → 마귀론_교재_흑백고딕_통합.pdf — 완성본 4권 이름 규칙)."""
    name = conf('BW_OUT_PDF')
    if name:
        return name
    out = conf('OUT_PDF') or 'book.pdf'
    return out.replace('표지포함', '흑백고딕') if '표지포함' in out else out[:-4] + '_흑백고딕.pdf'


def render_cover(work):
    """표지는 컬러 그대로 쓴다(완성본 4권 모두 컬러 표지 1면). 컬러 빌드와 같은 템플릿을 렌더한다."""
    src = ROOT / 'cover.html'
    if not src.exists():
        src = SKILL_DIR.parent / 'assets' / 'cover.html'
    if not src.exists():
        print('[render_bw] cover.html 없음 — 표지 생략')
        return None
    subprocess.run([sys.executable, str(SKILL_DIR / 'render_template.py'), str(src), f'{work}/cover.html'], check=True)
    subprocess.run([WEASY, '-e', 'utf-8', f'{work}/cover.html', f'{work}/cover.pdf'], check=True, capture_output=True)
    return f'{work}/cover.pdf'


def build():
    root = str(ROOT)
    book_parts, items = toc_md_parts(root)
    work = conf('BW_WORK') or f'{root}/_흑백고딕'   # 장별 동시 렌더는 작업 폴더를 따로 써야 body.html 이 안 섞인다
    for d in ('svg_bw', 'svg_gothic', 'assets_gray'):
        os.makedirs(f'{work}/{d}', exist_ok=True)
    chapters = sorted(f for f in glob.glob(f'{root}/chapters/[0-9][0-9]_*.md') if '연설문' not in f)
    only = conf('BW_ONLY')   # "07" 이면 07_*.md 한 장만
    if only:
        chapters = [f for f in chapters if os.path.basename(f).startswith(only + '_')]
        items = [(k, t) for k, t in items if int(k) == int(only)]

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
        bw_gothic.render(work, names)

    # 2) 본문
    parts = [mark_refs(drop_epigraph(open(f).read(), os.path.basename(f)).replace('](../assets/', f']({work}/assets_gray/')) for f in chapters]
    if book_parts:
        # 장 첫머리에 빈 .part-tab 을 둔다 — tabs.css 가 running element 로 오른쪽 여백에 건다.
        # 장 번호는 data-ch 로만 넘긴다(텍스트로 넣으면 본문에 숫자가 드러난다).
        def part_of(n):
            return max(i for i, (first, _) in enumerate(book_parts, 1) if first <= n)
        head = re.compile(r'^# 제(\d+)' + UNIT + r'\b', re.M)
        # T1: 홀수 쪽은 오른쪽 여백(.part-tab), 짝수 쪽은 왼쪽 여백(.part-tab-l) — 둘 다 바깥 가장자리
        parts = [head.sub(lambda m: f'<div class="part-tab part-tab-{part_of(int(m.group(1)))}" data-ch="{m.group(1)}"></div>\n\n'
                          f'<div class="part-tab-l part-tab-l{part_of(int(m.group(1)))}" data-ch="{m.group(1)}"></div>\n\n'
                          + m.group(0), t) for t in parts]
    if APPENDIX and os.path.exists(f'{root}/{APPENDIX}'):  # 장이 아니라서 장 탭·목차 행은 없다
        parts.append(mark_refs(open(f'{root}/{APPENDIX}', encoding='utf-8').read()))
    md = '\n\n<div style="page-break-before: always;"></div>\n\n'.join(parts)
    open(f'{work}/body.md', 'w').write(md)
    extra_css = ['-c', str(BW / 'tabs.css')] if book_parts else []
    subprocess.run(['pandoc', f'{work}/body.md', '-f', 'markdown', '-t', 'html5', '--wrap=preserve', '-s', '-c', str(BW / 'style_bw-gothic.css'), *extra_css,
                    '--embed-resources', '--resource-path', f'{root}/md:{root}/chapters:{root}', '--metadata', 'title=',
                    '-o', f'{work}/body.html'], check=True)
    # 굵은 말에 기울기(skewX)를 주려면 inline-block 이어야 하는데, 그러면 줄이 안 끊겨 윗줄이 벌어진다.
    # 띄어쓰기가 있는 굵은 말은 낱말마다 따로 감싸 줄 끝에서 끊기게 한다.
    h = open(f'{work}/body.html').read()
    h = re.sub(r'<strong>([^<]*?)</strong>', lambda m: ' '.join(f'<strong>{w}</strong>' for w in m.group(1).split(' ')) if ' ' in m.group(1) else m.group(0), h)
    if conf('BW_GAP_TAGGED'):   # 굵은 말 안에 기울임 성구(<em>계 11:3</em>) 등 태그가 들면 위 줄이 못 쪼개 덩어리째 다음 줄로 밀려 윗줄이 벌어졌다 — 태그 밖 띄어쓰기에서 낱말로 쪼갠다(종말론 10장 2꼭지·11장 8꼭지, 2026-12-06 사용자)
        def _split_tagged(m):
            tags = re.findall(r'<(/?)([a-zA-Z0-9]+)[^>]*?(/?)>', m.group(1))
            st = []
            for close, name, selfc in tags:   # 안쪽 태그가 em·span·i·a 이고 제자리에서 열리고 닫힐 때만 쪼갠다(<mark> 가 엇갈려 닫히는 굵은 말을 쪼개면 HTML 이 깨져 꼭지 내림이 멈췄다)
                if name.lower() not in ('em', 'span', 'i', 'a') or selfc: return m.group(0)
                if close:
                    if not st or st.pop() != name.lower(): return m.group(0)
                else: st.append(name.lower())
            if st: return m.group(0)
            words, cur, depth = [], '', 0
            for part in re.split(r'(<[^>]+>)', m.group(1)):
                if part.startswith('<'):
                    depth += -1 if part.startswith('</') else 1
                    cur += part
                elif depth == 0:
                    segs = part.split(' ')
                    cur += segs[0]
                    for s in segs[1:]:
                        words.append(cur); cur = s
                else:
                    cur += part
            words.append(cur)
            return ' '.join(f'<strong>{w}</strong>' for w in words if w)
        h = re.sub(r'<strong>((?:(?!</?strong\b).)*?<(?!/?strong\b)[^>]+>(?:(?!</?strong\b).)*?)</strong>', _split_tagged, h, flags=re.S)
    if conf('BW_GAP_FIX'):   # 굵은 말(inline-block)을 글자마다 쪼개 줄 끝에서 끊기게 한다 — 덩어리가 다음 줄로 밀려 윗줄 띄어쓰기가 벌어지던 것(구원론 2026-11-11)
        def _split(m):
            w = m.group(1)
            # 원어(히브리어·헬라어) 낱말은 한 덩어리로 두고 나머지만 글자마다 쪼갠다 — 글자와 모음 점이 갈라져 깨졌다(2026-12-01 계시록 7장 루아흐).
            # 예전엔 원어가 든 굵은 말을 통째로 안 쪼개 「때(time)·…·시간대(크로노스-χρόνος)」 덩어리가 넘어가 윗줄이 벌어졌다(2026-12-07 종말론 2장)
            seg = re.findall(r'[\u0590-\u05FF\uFB1D-\uFB4F\u0370-\u03FF\u1F00-\u1FFF\u0300-\u036F]+|.', w)
            if len(seg) < 2:
                return m.group(0)
            cls = ['gl'] + ['gm'] * (len(seg) - 2) + ['gr']
            return ''.join(f'<strong class="{c}">{ch}</strong>' for c, ch in zip(cls, seg))
        h = re.sub(r'<strong>([^<\s]+)</strong>', _split, h)
        h = h.replace('</head>', '<style>strong.gl { margin-right: 0; } strong.gm { margin: 0; } strong.gr { margin-left: 0; }</style>\n</head>', 1)
    h = re.sub(r'<br\s*/?>\n', '<br />', h)   # 인용(pre-line)에서 줄 끝 \ 가 <br>+줄바꿈 두 번으로 벌어지던 것
    h = re.sub(r'<h2([^>]*)>(\d+)\.\s+', r'<h2\1><span class="hn">\2</span>', h)   # 소제목 번호는 검정 칸으로
    # 「한눈에 보기」(제목+불릿)는 쪽 사이에서 쪼개지 않는다(2026-12-01 마귀론 p.132→133 사용자)
    h = re.sub(r'(<h2[^>]*>한눈에 보기.*?</h2>\s*<ul>.*?</ul>)', r'<div class="sumkeep">\1</div>', h, flags=re.S)
    # 「한눈에 보기」는 무조건 새 쪽에서 시작한다(2026-12-04 계시록 사용자 「모든 한눈에 보기는 무조건 새 페이지로」)
    h = h.replace('</head>', '<style>.sumkeep { break-inside: avoid; page-break-inside: avoid; break-before: page; page-break-before: always; }</style>\n</head>', 1)
    if conf('BW_TITLE_KEEPWORDS'):   # 장·절 제목을 어절 단위로만 줄바꿈(디자인 규격 「제목은 어절 단위로 줄을 바꾼다」, weasyprint 는 keep-all 미지원) — 구원론 2026-11-06
        def _kw(m):
            parts = re.split(r'(<[^>]+>)', m.group(2))
            parts = [p if p.startswith('<') else ' '.join(f'<span class="kw">{w}</span>' if w else '' for w in p.split(' ')) for p in parts]
            return m.group(1) + ''.join(parts) + m.group(3)
        h = re.sub(r'(<h[12][^>]*>)(.*?)(</h[12]>)', _kw, h, flags=re.S)
        h = h.replace('</head>', '<style>.kw { white-space: nowrap; }</style>\n</head>', 1)
    vd = conf('VERSE_DESIGN')   # 말씀 블록 디자인 8종 (verse_designs.py) — 빈 값이면 기본 인용 상자
    if vd:
        h = verse_designs.apply(h, vd)
        h = h.replace('</head>', '<style>' + open(BW / 'verse_designs.css').read() + '</style>\n</head>', 1)
    # 말씀 블록을 여는 한 문장("이렇게 말씀합니다.")이 쪽 끝에 홀로 남지 않게 다음 블록과 붙인다
    if conf('BW_LEAD_SHORT'):   # 여는 문단은 짧은 것(보이는 글자 LEAD_MAX 이하)만 묶는다 — 긴 문단까지 상자와 묶여 통째 넘어가며 앞 쪽이 비던 것(2026-12-05 계시록 66→67쪽 등 13곳)
        lead_max = int(conf('BW_LEAD_SHORT'))
        def _ld(m):
            return '<p class="lead">' if len(re.sub(r'<[^>]+>', '', m.group(1))) <= lead_max else '<p>'
        h = re.sub(r'<p>(?=((?:(?!</p>).)*)</p>\s*(?:<blockquote|<div class="vb"))', _ld, h, flags=re.S)
    else:
        h = re.sub(r'<p>(?=(?:(?!</p>).)*</p>\s*(?:<blockquote|<div class="vb"))', '<p class="lead">', h, flags=re.S)
    h = h.replace('</head>', '<style>p.lead { break-after: avoid; page-break-after: avoid; }</style>\n</head>', 1)
    if conf('BW_NO_WIDOW'):   # 문단 끝 어절이 한 글자("다.")만 윗줄에서 떨어지는 것 막기: 끝 두 어절을 묶고 끝 어절은 글자 사이 끊김 금지(구원론 2026-11-19 사용자)
        def _nw(m):
            inner = m.group(2)
            if '<img' in inner or '<svg' in inner:   # 그림 문단(캡션 없는 칠판 등)은 건너뛴다 — base64 그림 글자열을 훑느라 렌더가 멈췄다(2026-12-01)
                return m.group(0)
            mm = re.search(r'([^<>\s\u00a0]+)[ \u00a0]+([^<>\s\u00a0]+)((?:</[a-z]+>)*)$', inner)
            if not mm or len(mm.group(2)) < 2:
                return m.group(0)
            if conf('BW_NW_TAIL') and len(mm.group(2)) >= 5:   # 끝 어절이 길면 앞 어절과 묶지 않고 끝 네 글자만 묶는다 — 두 어절 덩어리가 통째로 넘어가 윗줄이 벌어졌다(종말론 18장 6꼭지, 2026-12-06 사용자)
                w = mm.group(2)
                return m.group(1) + inner[:mm.start()] + mm.group(1) + ' ' + w[:-4] + '\u2060'.join(w[-4:]) + mm.group(3) + m.group(3)
            last = '\u2060'.join(mm.group(2))
            return m.group(1) + inner[:mm.start()] + mm.group(1) + '\u00a0' + last + mm.group(3) + m.group(3)
        h = re.sub(r'(<p[^>]*>)(.*?)(</p>)', _nw, h, flags=re.S)
    if conf('BW_WIDOWS'):   # 문단을 쪽 사이에서 나눌 때 앞뒤 최소 줄 수(기본 CSS 3) — 3이면 4줄 자리에 5줄 문단이 통째 넘어가 앞 쪽이 빈다(2026-12-05 계시록 85·92쪽)
        w = conf('BW_WIDOWS')
        h = h.replace('</head>', f'<style>p {{ orphans: {w}; widows: {w}; }}</style>\n</head>', 1)
    pre_size = conf('BW_PRE_SIZE')   # 도식 박스(```) 글자 크기 — 빈 값이면 CSS 기본 9pt (구원론 11pt, 2026-11-06 저자 요청)
    if pre_size:
        h = h.replace('</head>', f'<style>pre {{ font-size: {pre_size}; }}</style>\n</head>', 1)
    pre_map = conf('BW_PRE_SIZES')   # 도식 박스별 크기 json(BOOK_ROOT 기준, [{"first_line","size"}]) — 박스마다 넘치지 않는 최대 크기. 빈 값이면 위 BW_PRE_SIZE 하나 (구원론 2026-11-06)
    if pre_map:
        import json
        sizes = {d['first_line']: d['size'] for d in json.load(open(ROOT / pre_map, encoding='utf-8'))}
        def _fit(m):
            txt = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
            first = next((l.strip() for l in txt.split('\n') if l.strip()), '')
            sz = sizes.get(first)
            return f'<pre{m.group(1)} style="font-size: {sz}">{m.group(2)}</pre>' if sz else m.group(0)
        h = re.sub(r'<pre([^>]*)>(.*?)</pre>', _fit, h, flags=re.S)
    # 원어(히브리어·헬라어) 글자는 한 가지 굵은 글꼴로 묶는다 — 대체 글꼴마다 굵기가 달라 하나는 얇고 하나는 두껍게 찍히던 것(2026-12-01 사용자 "굵기를 동일하게, 두꺼운 걸로")
    _ol = re.compile(r'[\u0590-\u05FF\uFB1D-\uFB4F\u0370-\u03FF\u1F00-\u1FFF]+(?:[\s\u0590-\u05FF\uFB1D-\uFB4F\u0370-\u03FF\u1F00-\u1FFF]*[\u0590-\u05FF\uFB1D-\uFB4F\u0370-\u03FF\u1F00-\u1FFF])?')
    _hd, _bd = h.split('<body', 1)
    _bd = re.sub(r'(>)([^<]+)', lambda m: m.group(1) + _ol.sub(lambda k: f'<span class="ol">{k.group(0)}</span>', m.group(2)), _bd)
    h = _hd + '<body' + _bd
    h = h.replace('</head>', '<style>.ol { font-family: "Arial Hebrew", "Arial", "Arial Unicode MS"; font-weight: 700; font-style: normal; }</style>\n</head>', 1)
    h, _gg = glyph_guard.fix_html(h)   # 네모(?)·컬러 이모지 막기 — pandoc 변형 선택자 삭제, 없는 글자는 흑백 대체 글꼴(2026-12-07)
    if _gg: print('[글자 가드] 본문:', _gg)
    open(f'{work}/body.html', 'w').write(h)
    vpy = str(Path(WEASY).parent / 'python')
    if not Path(vpy).exists():   # venv가 아닌 설치(brew 등): weasyprint 실행 파일의 #! 줄에 적힌 python을 쓴다
        _w = shutil.which(WEASY) or WEASY
        try:
            _first = open(_w, encoding='utf-8', errors='ignore').readline()
            vpy = _first[2:].strip().split()[0] if _first.startswith('#!') else sys.executable
        except OSError:
            vpy = sys.executable

    def _arg(key):   # 플래그 값이 "1" 이면 스크립트 기본값, 다른 숫자면 그 값을 넘긴다
        v = conf(key)
        return [] if v in ('', '1') else [v]

    def fill():   # 빈칸 메우기: 표 뒤 글 끌어올림 → 말씀 상자 언저리
        if conf('BW_TABLE_PULL'):   # 표가 통째로 다음 쪽으로 밀려 앞 쪽 아래가 비면 표 뒤 글을 끌어올린다(table_pull.py, 2026-12-05 계시록 사용자). 값이 "1"이면 25%, 숫자면 그 %
            subprocess.run([vpy, str(SKILL_DIR / 'table_pull.py'), f'{work}/body.html', *_arg('BW_TABLE_PULL')], check=True)
        if conf('BW_BOX_TIGHT'):   # M3 상자 여백·여는 문단 묶음 탓에 글이 넘어가 앞 쪽이 비는 곳만 고친다(box_tight.py, 2026-12-05 계시록)
            subprocess.run([vpy, str(SKILL_DIR / 'box_tight.py'), f'{work}/body.html'], check=True)
    fill()   # 꼭지 내림 앞에 한 번 — 뒤에 돌리면 글이 올라가 내림 결정이 낡는다(2026-12-05 계시록 77→78쪽 「올려도 돼」)
    if conf('BW_KEEP_SECTION'):   # 꼭지가 쪽 아래에서 잘리면 다음 쪽으로 내린다(keep_sections.py, 2026-12-04 계시록 사용자). 값이 "1"이 아닌 숫자면 제목+그 줄 수 이하만 걸린 꼭지도 내림
        subprocess.run([vpy, str(SKILL_DIR / 'keep_sections.py'), f'{work}/body.html', *_arg('BW_KEEP_SECTION')], check=True,
                       env={**os.environ, 'KEEP_FORCE': conf('BW_KEEP_FORCE') or '', 'KEEP_NOPUSH': conf('BW_KEEP_NOPUSH') or ''})   # 장 지정 강제 내림(2026-12-10 종말론)
        fill()   # 내림으로 뒤 배치가 바뀌어 새로 생긴 빈칸
    if conf('BW_GAP_TRACK'):   # 못 쪼개는 덩어리(장절 괄호 등)가 다음 줄로 넘어가 윗줄이 벌어진 문단만 자간을 조금 바꿔 줄바꿈 자리를 옮긴다 — 줄 수 그대로인 값만 받아 쪽 배치는 안 바뀐다(gap_track.py, 2026-12-07 종말론 20줄 연구)
        subprocess.run([vpy, str(SKILL_DIR / 'gap_track.py'), f'{work}/body.html'], check=True)
    body = f'{work}/_본문.pdf'
    subprocess.run([WEASY, '-e', 'utf-8', f'{work}/body.html', body], check=True, capture_output=True)
    for f in ('body.md', 'body.html'):
        if not os.environ.get('BW_KEEP_HTML'):   # 디버그: 본문 HTML 을 남겨 배치 실험에 쓴다
            os.remove(f'{work}/{f}')

    if conf('BW_BODY_ONLY'):   # 본문만(표지·반표제지·머리말·목차·속표지·맺음말·뒷장 없음) — 2026-11-30 사용자 「내용만」
        out = f'{work}/{bw_out_name()}'
        shutil.move(body, out)
        print('흑백 본문만', len(PdfReader(out).pages), '쪽 →', out)
        return

    # 3) 목차: 목차.md 제목 + 본문에 실제로 찍힌 쪽번호
    rd = PdfReader(body); starts = {}
    for i in range(1, len(rd.pages) + 1):
        t = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-layout', body, '-'], capture_output=True, text=True).stdout
        L = [l.strip() for l in t.splitlines() if l.strip()]
        for l in L[:3]:
            m = re.match(r'제\s*(\d+)\s*' + UNIT + r'\s*·', l)
            if m and int(m.group(1)) not in starts:
                starts[int(m.group(1))] = L[-1]
    # 원고가 아직 없는 장(자막 미확보 등)은 목차에 「수록 예정」으로 자리만 둔다
    assert len(starts) == len(chapters), ('본문 장 수와 원고 수가 다르다', len(starts), len(chapters))

    def row(k, t):
        return f"<tr><td class='n'>{k}</td><td class='t'>{html.escape(t)}</td><td class='pg'>{starts.get(int(k), '수록 예정')}</td></tr>\n"
    if book_parts:
        bounds = [first for first, _ in book_parts] + [10 ** 6]
        toc = '<style>td { padding: 2px 4px; } .part { margin-top: 8px; } .parthead { margin-bottom: 2px; }</style>\n'  # 부 머리가 늘어난 만큼 행을 좁혀 한 면에 담는다
        for i, (first, title) in enumerate(book_parts):
            rows = ''.join(row(k, t) for k, t in items if first <= int(k) < bounds[i + 1])
            toc += (f"<div class='part'><div class='parthead'><span class='pno'>제{i + 1}부</span>"
                    f"<span class='ptitle'>{html.escape(title)}</span></div><table>\n{rows}</table></div>\n")
    else:
        toc = '<table>\n' + ''.join(row(k, t) for k, t in items) + '</table>\n'
    open(f'{work}/목차.html', 'w').write(glyph_guard.fix_html(open(BW / 'toc_head.html').read() + toc + '</body></html>')[0])
    subprocess.run([WEASY, f'{work}/목차.html', f'{work}/_목차.pdf'], check=True, capture_output=True)

    # 4) 합본: 표지 + [반표제지] + 공통 머리말 + 목차 + 본문 + 공통 맺음말 [+ 용어 해설 + 성구 색인 + 뒷장]
    w = PdfWriter()
    pw, ph = float(rd.pages[0].mediabox.width), float(rd.pages[0].mediabox.height)

    def pad_recto():  # 다음 쪽이 오른쪽(홀수 쪽)이 되도록 백지를 채운다 — 표지가 1쪽
        if len(w.pages) % 2 == 1:
            w.add_blank_page(width=pw, height=ph)

    out = f'{work}/{bw_out_name()}'
    if os.path.exists(out):   # 열어 둔 PDF를 미리보기가 다시 저장했으면 알린다(2026-12-08)
        import page_seq
        if page_seq.resaved(out):
            print('[쪽 관문] ⚠️ 기존 합본이 미리보기 등으로 다시 저장된 흔적(Quartz)이 있다 — 사용자 수정본일 수 있으니 덮어쓰기 전에 확인')
    # 승인된 앞표지 PDF(textbook-spread front_<slug>.pdf) — 다시 렌더해도 새 표지가 남게(2026-12-06). 키 없으면 auto_cover, ""면 cover.html
    cover_pdf = conf('BW_COVER_PDF', auto_cover(out))
    if cover_pdf:
        print('[render_bw] 표지 →', cover_pdf)
        cp = PdfReader(cover_pdf if os.path.isabs(cover_pdf) else f'{root}/{cover_pdf}').pages[0]
        cp.scale_to(pw, ph); w.add_page(cp)
    else:
        cover = render_cover(work)
        if cover:
            w.add_page(PdfReader(cover).pages[0])
    if HALFTITLE:  # 앞면지(백지, 2쪽) + 반표제지(3쪽). 반표제지 뒷면(4쪽)은 기관 소개 — 소개가 머리말 맞은편 왼쪽에 그대로 남는다
        w.add_blank_page(width=pw, height=ph)
        for p in PdfReader(bwm.halftitle(WEASY, conf('BOOK_TITLE') or ROOT.name, f'{work}/_반표제지.pdf')).pages: w.add_page(p)
    if PREFACE and PREFACE_RECTO:  # 책별 머리말(1면)은 오른쪽에서 — 반표제지 뒤 백지(2026-12-05 승인 배치)
        pad_recto()
    if PREFACE:  # 책별 머리말_시안(1면) 또는 공통 머리말(기관 소개 1면 + 머리말 2면)
        print('[render_bw] 머리말 →', PREFACE)
        for p in PdfReader(PREFACE).pages: w.add_page(p)
    pad_recto()   # 목차는 오른쪽에서
    for p in PdfReader(f'{work}/_목차.pdf').pages: w.add_page(p)
    pad_recto()   # 본문 1쪽 = 오른쪽(홀수) — weasyprint 본문 1쪽이 :right 라 탭·쪽 홀짝이 책과 맞는다
    for p in rd.pages: w.add_page(p)
    extra = []  # (이름, PDF 경로) — 맺음말 다음, 뒷장 앞에 오른쪽 쪽부터 시작한다
    gloss_json = f'{root}/{GLOSSARY}' if GLOSSARY else None
    if gloss_json and os.path.exists(gloss_json):
        pdf, n, bad = bwm.glossary(WEASY, gloss_json, chapters, f'{work}/_용어해설.pdf')
        print(f'[render_bw] 용어 해설 {n}개' + (f' (본문에 없어 뺀 것 {bad})' if bad else ''))
        extra.append(('용어 해설', pdf))
    elif GLOSSARY:
        print(f'[render_bw] {GLOSSARY} 없음 — 용어 해설 생략')
    if VERSE_INDEX:
        pdf, n = bwm.verse_index(WEASY, body, f'{work}/_성구색인.pdf')
        print(f'[render_bw] 성구 색인 {n}곳')
        extra.append(('성구 색인', pdf))
    if EPILOGUE:  # 맺음말(본문 1면 + 뒷장 1면) — 보드 7줄: 맺음말·각 절·뒷장 모두 오른쪽 시작, 끝은 뒷면지
        print('[render_bw] 맺음말 →', EPILOGUE)
        ep = PdfReader(EPILOGUE).pages
        pad_recto(); w.add_page(ep[0])                           # 맺음말
        for _, pdf in extra:
            pad_recto()
            for p in PdfReader(pdf).pages: w.add_page(p)
        pad_recto()
        for p in ep[1:]: w.add_page(p)                           # 뒷장
        if len(w.pages) % 2 == 1:
            w.add_blank_page(width=pw, height=ph)                # 뒷면지
    w.write(out)
    for f in ('cover.html', 'cover.pdf', '_본문.pdf', '_목차.pdf', '_반표제지.pdf', '_용어해설.pdf', '_성구색인.pdf'):
        if os.path.exists(f'{work}/{f}'):
            os.remove(f'{work}/{f}')
    print('흑백 합본', len(w.pages), '쪽 →', out)
    if not glyph_guard.check_pdf(out):   # 네모·컬러 이모지가 남으면 내보내지 않는다(2026-12-07)
        sys.exit(1)
    import page_seq   # 쪽번호 끊김 관문(2026-12-08 부활 책 95쪽 사라짐)
    _g = page_seq.gaps(out)
    print('[쪽 관문]', '✅ 쪽번호 끊김 0' if not _g else f'❌ 끊김 {_g}')
    if _g:
        sys.exit(1)
    if not (conf('BW_ONLY') or conf('BW_BODY_ONLY') or conf('BW_OUT_PDF')):   # 책 전체 렌더면 버전 도장 + <책>/종합본/ 에 쌓기(2026-12-10 사용자 「할 때마다 버전 표시」)
        import version_stamp
        version_stamp.new_version(str(root), out, bool(HALFTITLE))

    dest = conf('DEST_COPY')
    if dest and os.path.isdir(dest):
        shutil.copy(out, dest)
        print('사본 →', dest)


if __name__ == '__main__':
    build()
