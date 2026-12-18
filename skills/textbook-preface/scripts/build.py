#!/usr/bin/env python3
"""머리말 1면 + 맺음말 2면(본문+뒷장) 렌더.

사용: python3 build.py <BOOK_ROOT> <책제목> [맺음말 첫 줄 이름]
  첫 줄 이름: "지금까지 ○○을 함께 공부하였습니다."의 ○○. 생략하면 책제목. 제목이 문장꼴이면 넘긴다(예: 제목 "종교개혁 할 때" → "종교개혁")
입력: <BOOK_ROOT>/머리말맺음말_시안/머리말_본문.txt, 맺음말_본문.txt  (빈 줄로 문단 구분, 문단은 평문)
출력: 같은 폴더에 preface.html·epilogue.html·머리말_시안.pdf·맺음말_시안.pdf·<책제목>_머리말_맺음말.pdf·p-N.png
고정 문구(감사·목적·서명·뒷장)와 저자 정보는 머리말_취향.md에서 채운다(책 폴더 → 위로 올라가며 찾음). 본문 txt에는 넣지 않는다.
"""
import html, os, re, shutil, subprocess, sys

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEASY = 'weasyprint'
BANNED = ['—', '–', '헛방', '산통', '도루묵', '<b>', '<h', '**']
FIXED_BITS = ['{{']
# 넘치면 줄간격·여백을 이 순서로 줄인다(처음 값 = 템플릿 기본)
FITS = {'머리말': [('1.85', '2.6cm 2.4cm 2.4cm'), ('1.78', '2.3cm 2.3cm 2.1cm'),
                  ('1.72', '2.1cm 2.2cm 1.9cm'), ('1.66', '1.9cm 2.1cm 1.7cm')],
        '맺음말': [('1.75', '2.4cm 2.4cm 2.2cm'), ('1.7', '2.2cm 2.3cm 2cm'),
                  ('1.66', '2cm 2.2cm 1.8cm'), ('1.6', '1.9cm 2.1cm 1.7cm')]}
WANT = {'머리말': 1, '맺음말': 2}


def particle(word):
    """받침 있으면 '을', 없으면 '를'."""
    c = word.strip()[-1]
    if '가' <= c <= '힣':
        return '을' if (ord(c) - 0xAC00) % 28 else '를'
    return '을'


def paras(path):
    txt = open(path, encoding='utf-8').read().strip()
    ps = [re.sub(r'\s*\n\s*', ' ', p).strip() for p in re.split(r'\n\s*\n', txt) if p.strip()]
    for p in ps:
        for b in BANNED:
            if b in p:
                sys.exit(f'금지 표현 "{b}": {p[:40]}…')
        for f in FIXED_BITS:
            if f in p:
                sys.exit(f'고정 문구 "{f}"는 템플릿에 이미 있다. 본문에서 빼라: {p[:40]}…')
    return ''.join(f'  <p>{html.escape(p, quote=False)}</p>\n\n' for p in ps)


def pages(pdf):
    out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    return int(out.split('Pages:')[1].split()[0])


def taste(root):
    """머리말_취향.md: 책 폴더에 있으면 그것, 없으면 프로젝트 루트(책 폴더에서 위로 올라가며 찾는다)의 것. `- 이름: 값` 줄만 읽는다."""
    for d in [root, *map(str, __import__('pathlib').Path(root).parents)]:
        f = os.path.join(d, '머리말_취향.md')
        if os.path.exists(f):
            kv = dict(re.findall(r'^- ([^:\n]+?):[ \t]*(.*)$', open(f, encoding='utf-8').read(), re.M))
            need = ['저자', '머리말 감사', '머리말 목적', '맺음말 감사']
            empty = [k for k in need if not kv.get(k, '').strip()]
            if empty:
                sys.exit(f'{f}에 {", ".join(empty)}이(가) 비어 있다. 사용자에게 묻고 채운 뒤 다시 돌린다.')
            return f, kv
    sys.exit('머리말_취향.md가 없다. 엔진 templates/머리말_취향.md를 프로젝트 루트에 복사하고 저자 정보를 채운다.')


def fill(tpl, kv, out_dir):
    ph = kv.get('사진', '').strip()
    if ph and os.path.exists(ph):
        shutil.copy(ph, os.path.join(out_dir, 'author_photo' + os.path.splitext(ph)[1]))
        img = f'  <img class="photo" src="author_photo{os.path.splitext(ph)[1]}" alt="저자 사진">\n'
    else:
        img = ''
    tpl = tpl.replace('{{PHOTO}}', img)
    q = kv.get('뒷장 인용', '').strip()
    tpl = tpl.replace('{{뒷장 인용}}', f'“{html.escape(q)}”' if q else '')
    for k in ['저자', '소속', '직함', '출판사', '인용 출처', '머리말 감사', '머리말 목적', '맺음말 감사']:
        tpl = tpl.replace('{{' + k + '}}', html.escape(kv.get(k, '').strip(), quote=False))
    return tpl


def render(kind, out_dir, body, title, kv):
    name = {'머리말': 'preface', '맺음말': 'epilogue'}[kind]   # 템플릿 파일 이름(assets/preface.html, epilogue.html)
    tpl = open(f'{SK}/assets/{name}.html', encoding='utf-8').read()
    tpl = fill(tpl, kv, out_dir).replace('{{BODY}}', body).replace('{{TITLE}}', title + particle(title))
    src, pdf = f'{out_dir}/{name}.html', f'{out_dir}/{kind}_시안.pdf'
    for lh, mg in FITS[kind]:
        h = re.sub(r'(body \{[^}]*line-height:)[0-9.]+', r'\g<1>' + lh, tpl, count=1)
        h = re.sub(r'@page \{ size:A4; margin:[^;]+;', f'@page {{ size:A4; margin:{mg};', h, count=1)
        open(src, 'w', encoding='utf-8').write(h)
        subprocess.run([WEASY, src, pdf], capture_output=True, cwd=out_dir)
        if pages(pdf) == WANT[kind]:
            return pdf, lh
    sys.exit(f'{kind}가 {WANT[kind]}면을 넘는다({pages(pdf)}면). 본문 문단을 줄여라.')


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    root, title = os.path.abspath(sys.argv[1]), sys.argv[2]
    subject = sys.argv[3] if len(sys.argv) == 4 else title
    out = f'{root}/머리말맺음말_시안'
    tf, kv = taste(root)
    pp, lp = render('머리말', out, paras(f'{out}/머리말_본문.txt'), title, kv)
    ep, le = render('맺음말', out, paras(f'{out}/맺음말_본문.txt'), subject, kv)
    final = f'{out}/{title}_머리말_맺음말.pdf'
    subprocess.run(['pdfunite', pp, ep, final], check=True)
    subprocess.run(['pdftoppm', '-r', '60', '-png', final, f'{out}/p'], check=True)
    print(f'취향: {tf}')
    print(f'OK {pages(final)}면 (머리말 줄간격 {lp}, 맺음말 {le}) → {final}')


if __name__ == '__main__':
    main()
