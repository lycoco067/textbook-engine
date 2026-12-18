# img_raw(내려받은 원본) → img(흑백 처리본). 원본은 건드리지 않는다.
import subprocess, sys, os
import numpy as np
from PIL import Image
R = sys.argv[1]; O = sys.argv[2]
def mg(*a): subprocess.run(['magick', *a], check=True)

# B1 — 원화 인물 얼굴, 거친 흑백 그레인(스토캐스틱 하프톤)
mg(f'{R}/raw_4.jpg', '-crop', '1000x1250+0+1400', '+repage', '-colorspace', 'gray', '-resize', '1600x',
   '-normalize', '-gamma', '1.25', '-sigmoidal-contrast', '3x50%', '-attenuate', '2.2', '+noise', 'Gaussian', '-threshold', '50%',
   '-morphology', 'Close', 'Disk:0.6', f'{O}/b1_face.png')
# B2 — 유적 사진, 흑백 + 필름 그레인 (A4 비율로 크롭)
mg(f'{R}/raw_6.JPG', '-gravity', 'center', '-crop', '2592x3666+0+0', '+repage', '-colorspace', 'gray', '-resize', '1700x',
   '-normalize', '-sigmoidal-contrast', '4x50%', '-attenuate', '0.35', '+noise', 'Gaussian', f'{O}/b2_ruins.jpg')
# B2 여백 소품 — 원화 판화의 인물, 종이색 날림
mg(f'{R}/raw_2.jpg', '-crop', '950x700+1350+330', '+repage', '-colorspace', 'gray', '-level', '15%,80%', '-resize', '900x', f'{O}/b2_angel.png')
# B4 — 19세기 사진(D081), 흑백 고대비
mg(f'{R}/raw_5.png', '-colorspace', 'gray', '-resize', '1600x', '-normalize', '-sigmoidal-contrast', '5x50%',
   '-attenuate', '0.3', '+noise', 'Gaussian', f'{O}/b4_pool.jpg')
# B5 — 실루엣(PD SVG) → 검정 PNG + 행별 왼쪽 윤곽(텍스트 감싸기용)
mg('-density', '300', '-background', 'none', f'{R}/raw_8.svg', '-trim', '+repage', '-flop', '-fill', 'black', '-colorize', '100', '-resize', '1200x', f'{O}/b5_angel.png')
# B6 — 원화 손 부분(두 손), 흑백 고대비 그레인
mg(f'{R}/raw_4.jpg', '-crop', '1150x1050+150+1300', '+repage', '-colorspace', 'gray', '-resize', '1500x',
   '-normalize', '-sigmoidal-contrast', '7x50%', '-attenuate', '0.4', '+noise', 'Gaussian', f'{O}/b6_hands.jpg')

# ── 2차(B2 다섯 펼침면) ──
# B2-1 호가스 판화 그림 부분(글자 띠 제외), 종이색 날림
mg(f'{R}/raw_2.jpg', '-crop', '2900x2300+470+180', '+repage', '-colorspace', 'gray', '-level', '12%,88%', '-resize', '1400x', f'{O}/b2_1_engr.jpg')
# B2-3 원화 인물, 연속 톤 흑백(전면용 세로 크롭)
mg(f'{R}/raw_4.jpg', '-crop', '1150x1620+0+1100', '+repage', '-colorspace', 'gray', '-normalize', '-sigmoidal-contrast', '4x45%',
   '-attenuate', '0.3', '+noise', 'Gaussian', '-resize', '1500x', f'{O}/b2_3_full.jpg')
# B2-4 19세기 못 사진(상단 사진용)
mg(f'{R}/raw_5.png', '-colorspace', 'gray', '-normalize', '-resize', '1400x', f'{O}/b2_4_photo.jpg')
# 여백 식물 — 쾰러 약용식물도감 밀(1887) 부분, 흑백 + 바탕 흰색
mg(f'{R}/raw_11.jpg', '-crop', '240x591+150+0', '+repage', '-colorspace', 'gray', '-level', '10%,85%', '-resize', 'x1400', f'{O}/b2_wheat.png')
mg(f'{R}/raw_11.jpg', '-crop', '135x120+22+262', '+repage', '-colorspace', 'gray', '-level', '10%,80%', '-resize', '600x', f'{O}/b2_leaf.png')
