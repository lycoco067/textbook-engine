# img_raw(내려받은 원본) → img(흑백·그레인 처리본). 원본은 건드리지 않는다.  사용: python3 process.py
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT
R, O = OUT + '/img_raw', OUT + '/img'
os.makedirs(O, exist_ok=True)
def mg(*a): subprocess.run(['magick', *a], check=True)
GRAIN = ['-attenuate', '0.35', '+noise', 'Gaussian']
HALFTONE = ['-attenuate', '2.2', '+noise', 'Gaussian', '-threshold', '50%', '-morphology', 'Close', 'Disk:0.6']
only = sys.argv[1:]
def want(k): return not only or k in only

if want('m1'):   # row1 M1 — 그림 일부(손가락 부분), 흑백 그레인
    mg(f'{R}/r04_caravaggio_thomas.jpg', '-crop', '1650x1310+620+700', '+repage', '-colorspace', 'gray', '-resize', '1200x',
       '-normalize', '-sigmoidal-contrast', '4x45%', *GRAIN, f'{O}/m1_thomas.jpg')
if want('p1'):   # row2 1부 포스터 — 얼굴 그림, 거친 흑백 하프톤
    mg(f'{R}/r01_rembrandt_head_christ.jpg', '-crop', '860x1180+300+120', '+repage', '-colorspace', 'gray', '-resize', '1500x',
       '-normalize', '-gamma', '1.5', '-sigmoidal-contrast', '4x45%', *HALFTONE, f'{O}/p1_christ.png')
if want('p4'):   # row2 4부 포스터 — 인물과 손 그림
    mg(f'{R}/r02_elgreco_healing_blind.jpg', '-crop', '1150x1500+430+800', '+repage', '-colorspace', 'gray', '-resize', '1500x',
       '-normalize', '-sigmoidal-contrast', '4x50%', *HALFTONE, f'{O}/p4_blind.png')
if want('p6'):   # row2 6부 흑백 분할 — 뒤러 「기도하는 손」, 푸른 종이 바탕을 걷어내고 손만 남긴다(선 밀도로 윤곽을 잡음)
    from scipy import ndimage as nd
    im = Image.open(f'{R}/r03_durer_praying_hands.jpg').convert('RGB').crop((150, 560, 2150, 3260)).resize((1000, 1350))
    a = np.asarray(im).astype(float); g0 = a.mean(2)
    hp = np.abs(g0 - np.asarray(Image.fromarray(g0.astype('uint8')).filter(ImageFilter.GaussianBlur(4))).astype(float))
    e = np.asarray(Image.fromarray(np.clip(hp * 8, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(14))).astype(float)
    m = nd.binary_opening(nd.binary_closing(e > 98, iterations=6), iterations=8)
    lab, k = nd.label(m); m = lab == (np.argmax(nd.sum(m, lab, range(1, k + 1))) + 1); m = nd.binary_fill_holes(m)
    m = Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(2))
    lo, hi = np.percentile(g0, 3), np.percentile(g0, 99.5)
    g = Image.fromarray(np.clip((g0 - lo) / (hi - lo) * 255, 0, 255).astype('uint8'))
    Image.merge('LA', (g, m)).save(f'{O}/p6_hands.png')
if want('c1'):   # row3 1부 2장 — 비둘기 선화(PSF), 흰 바탕을 투명으로
    im = Image.open(f'{R}/r05_dove_psf.png').convert('L')
    a = Image.eval(im, lambda v: 255 - v)
    Image.merge('LA', (Image.new('L', im.size, 0), a)).resize((900, int(900 * im.height / im.width))).save(f'{O}/c1_dove.png')
if want('c2'):   # row3 5부 34장 — 쾰러 약용식물도감 포도나무(1887) 가지, 흑백 판화 톤
    mg(f'{R}/r06_kohler_vitis.jpg', '-crop', '1080x1150+40+70', '+repage', '-colorspace', 'gray', '-level', '18%,82%', '-resize', '1100x', f'{O}/c2_vine.png')
if want('c3'):   # row3 4부 26장 — 동판화
    mg(f'{R}/r07_rembrandt_lazarus.jpg', '-crop', '2200x2900+200+520', '+repage', '-colorspace', 'gray', '-normalize', '-resize', '1400x', *GRAIN, f'{O}/c3_lazarus.jpg')
if want('d1'):   # row4 2부 12장 — 세로 그림 띠
    mg(f'{R}/r10_michelangelo_last_judgement.jpg', '-crop', '760x4229+1540+0', '+repage', '-colorspace', 'gray', '-normalize', '-sigmoidal-contrast', '3x50%', '-resize', '500x', *GRAIN, f'{O}/d1_judgement.jpg')
if want('d3a'):  # row4 5부 30장 — 뒤러 소수난 「발을 씻기심」 목판화
    mg(f'{R}/r12_durer_footwashing.jpg', '-crop', '1440x1880+120+150', '+repage', '-colorspace', 'gray', '-level', '10%,88%', '-resize', '1200x', f'{O}/d3a_footwash.jpg')
if want('d3c'):  # row4 6부 42장 — 치세리 「에케 호모」 전면(세로 크롭)
    mg(f'{R}/r08_ciseri_ecce_homo.jpg', '-crop', '1805x2553+620+0', '+repage', '-colorspace', 'gray', '-normalize', '-sigmoidal-contrast', '4x45%', '-resize', '1500x', *GRAIN, f'{O}/d3c_ecce.jpg')
if want('d3d'):  # row4 2부 9장 — 밀레 「이삭 줍는 여인들」 + 쾰러 밀(1887)
    mg(f'{R}/r09_millet_gleaners.jpg', '-gravity', 'center', '-crop', '3840x2400+0+0', '+repage', '-colorspace', 'gray', '-normalize', '-sigmoidal-contrast', '3x45%', '-resize', '1400x', *GRAIN, f'{O}/d3d_gleaners.jpg')
    mg(f'{R}/r13_kohler_triticum.jpg', '-crop', '240x591+150+0', '+repage', '-colorspace', 'gray', '-level', '10%,85%', '-resize', 'x1400', f'{O}/d3d_wheat.png')
if want('d4'):   # row4 4부 28장 — 뱀 실루엣(PD SVG 렌더) 검정
    mg(f'{R}/r11_snake.png', '-trim', '+repage', '-fill', 'black', '-colorize', '100', '-resize', '900x', f'{O}/d4_snake.png')
if want('d1l'):  # row4 2부 13장 — 세로 그림 띠(아래쪽)
    mg(f'{R}/r10_michelangelo_last_judgement.jpg', '-crop', '240x4229+2210+0', '+repage', '-colorspace', 'gray', '-normalize', '-sigmoidal-contrast', '3x50%', '-resize', '240x', *GRAIN, f'{O}/d1l_martyrs.jpg')
if want('d3b'):  # row4 펼침면 ②⑤ — 호이테마 「날아가는 새 세 마리」 석판화, 새 한 마리씩 오려 검정 먹으로
    from scipy import ndimage as nd
    g = np.asarray(Image.open(f'{R}/r16_hoytema_three_birds.jpg').convert('L')).astype(float)
    ink = g < 150
    lab, k = nd.label(nd.binary_closing(ink, iterations=6))
    big = np.argsort(-nd.sum(np.ones_like(ink), lab, range(1, k + 1)))[:3] + 1
    dist = np.stack([nd.distance_transform_edt(lab != b) for b in big])
    near = dist.argmin(0); far = dist.min(0) > 60
    alpha = np.clip((205 - g) / (205 - 95), 0, 1)
    for i in range(3):
        m = (near == i) & ~far & nd.binary_dilation(lab == big[i], iterations=40)
        a = (alpha * m * 255).astype('uint8'); bb = Image.fromarray(a).getbbox()
        im = Image.merge('LA', (Image.new('L', a.shape[::-1], 0), Image.fromarray(a))).crop(bb)
        im.thumbnail((1400, 1400)); im.save(f'{O}/d3_bird{i + 1}.png')
print('ok')
