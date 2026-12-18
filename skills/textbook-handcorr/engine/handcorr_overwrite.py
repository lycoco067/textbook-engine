"""손교정 사진에서 펜으로 칠하거나 덧써서 지운 구간(mark=over)을 글줄별 [x0,x1]과 글자 범위로 잰다.

사용: python3 -I handcorr_overwrite.py <photo> <out_json> [annot_jpg] [cache_dir]
출력 JSON: [{"id","kind","line","x0","x1","char_range":[a,b],"text_guess"}...]
  kind = "fill"(굵게 칠함·두꺼운 취소선) | "underline"(가는 손 밑줄·취소선. 줄이 덮은 글자 전부가 지운 범위. 양끝을 한 글자 폭 반쯤 넓혀 환산)
  id = 칠함 하나(두 줄 이상 이어지면 같은 id). line = OCR 글줄 텍스트. x0,x1 = 그 줄 박스 안 가로 비율(0~1).
  char_range = 줄 텍스트의 추정 글자 위치 [a,b) (한글 1.0·영문숫자 0.55·공백 0.35 폭 가정). text_guess = 그 구간 글자.
  못 찾으면 [].
방법: OCR 글줄 박스 안에서 열마다 (a) 먹이 박스 높이의 대부분을 덮거나 (b) 인쇄 검정이 아닌 펜색이 있는 열을 찾아 이어 붙인다.
밑줄 방법: 글줄 박스(아래로 0.45줄 높이 확장) 안에서 먹 마스크를 +-6도 기울여 가며 가로로 길게(글줄 높이 2.5배 이상) 이어진 가는 선분을 찾는다. 글자 획은 이렇게 길게 이어지지 않는다.
한계: 후보를 내는 도구다. 글자 경계는 ±1~2자 오차가 나므로 앞뒤 글자는 사진을 보고 확정한다.
  OCR 이 칠한 줄을 못 읽으면(글줄 자체가 없으면) 그 줄은 놓친다.
"""
import hashlib
import json
import os
import subprocess
import sys

import cv2
import numpy as np

photo, out_json = sys.argv[1], sys.argv[2]
annot = sys.argv[3] if len(sys.argv) > 3 else None
cache = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser('~/.cache/handcorr_ocr')
os.makedirs(cache, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
ocr_bin = os.path.join(cache, 'ocr')
if not os.path.exists(ocr_bin):
    subprocess.run(['swiftc', '-O', os.path.join(here, 'handcorr_ocr.swift'), '-o', ocr_bin], check=True)


def ocr(path):
    cp = os.path.join(cache, hashlib.md5(path.encode()).hexdigest() + '.json')
    if os.path.exists(cp):
        return json.load(open(cp))
    res = subprocess.run([ocr_bin, path], capture_output=True, text=True, check=True).stdout
    open(cp, 'w').write(res)
    return json.loads(res)


img = cv2.imread(photo)
if img.shape[1] > img.shape[0]:  # 옆으로 찍힌 사진은 세운다
    img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    photo = os.path.join(cache, 'rot_' + hashlib.md5(photo.encode()).hexdigest() + '.jpg')
    cv2.imwrite(photo, img)
H0, W0 = img.shape[:2]
sc = 1500 / W0 if W0 > 1500 else 1.0
if sc < 1:
    img = cv2.resize(img, (1500, int(H0 * sc)))
H, W = img.shape[:2]
lines = [l for l in ocr(photo) if len(l['t']) >= 3]
lines.sort(key=lambda l: l['y'])

gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
ink = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                            cv2.THRESH_BINARY_INV, 41, 14) > 0
# 펜색 = 채도가 높고 어두운 것(인쇄 검정·종이 그림자는 채도가 낮다)
bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (31, 31)))
dark = cv2.subtract(bg, gray)  # 배경(종이·회색 인용 박스)보다 얼마나 어두운가
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
sat_floor = max(70, int(np.percentile(hsv[..., 1], 90)) + 25)
pen = (hsv[..., 1] > sat_floor) & (hsv[..., 2] < 215)
pen = cv2.morphologyEx(pen.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0


def cw(c):  # 글자 폭 가중
    if c == ' ':
        return 0.35
    return 1.0 if ord(c) > 0x2E80 else 0.55


def char_pos(text, r):  # 가로 비율 -> 글자 위치(실수)
    ws = np.cumsum([0] + [cw(c) for c in text])
    return float(np.interp(r * ws[-1], ws, range(len(ws))))


def runs(mask, min_w, gap):
    idx = np.where(mask)[0]
    out = []
    if len(idx) == 0:
        return out
    s = p = idx[0]
    for i in idx[1:]:
        if i - p > gap:
            out.append((s, p))
            s = i
        p = i
    out.append((s, p))
    return [(a, b) for a, b in out if b - a + 1 >= min_w]


found = []  # (line_idx, x0r, x1r, kind)
for li, ln in enumerate(lines):
    lx0, lx1 = int(ln['x'] * W), int((ln['x'] + ln['w']) * W)
    lh = max(int(ln['h'] * H), 8)
    y0, y1 = max(int(ln['y'] * H) - lh // 10, 0), min(int((ln['y'] + ln['h']) * H) + lh // 10, H)
    lx0, lx1 = max(lx0 - lh // 2, 0), min(lx1 + lh // 2, W)
    if lx1 - lx0 < 30:
        continue
    box_ink = ink[y0:y1, lx0:lx1]
    box_pen = pen[y0:y1, lx0:lx1]
    bh = y1 - y0
    if box_ink.mean() > 0.4:  # 검은 바탕 표 머리글(흰 글씨)은 칠함이 아니다
        continue
    bdark = dark[y0:y1, lx0:lx1]
    # (1) 굵은 덩어리: 연필·펜으로 칠한 띠는 획이 인쇄 글자(두께 2~3px)보다 훨씬 굵다. 두께 th 이상인 것만 남긴다
    th = max(int(lh * 0.6), 7)
    thick = cv2.morphologyEx((bdark > 40).astype(np.uint8), cv2.MORPH_OPEN,
                             np.ones((th, max(int(lh * 0.9), 6)), np.uint8)) > 0
    # (2) 긴 가로 먹줄(취소선): 두께 2px 이상으로 글자 한 칸 반보다 길게 끊김 없이 이어진 가로 연속. 글자 획은 이렇게 길게 안 이어진다
    m = (bdark > 40).astype(np.uint8)
    m2 = m[:-1] & m[1:]
    horiz = cv2.morphologyEx(m2, cv2.MORPH_OPEN, np.ones((1, max(int(lh * 1.5), 10)), np.uint8)) > 0
    horiz = horiz[int(bh * 0.15):int(bh * 0.9)]
    band_h = horiz.any(axis=0)
    band = (thick.any(axis=0) | (band_h > 0)).astype(float)
    kern = np.ones(max(lh // 6, 3)) / max(lh // 6, 3)
    hit = np.convolve(band, kern, 'same') > 0.5
    for a, b in runs(hit, int(lh * 1.2), int(lh * 0.6)):
        x0r, x1r = a / (lx1 - lx0), (b + 1) / (lx1 - lx0)
        # 박스 밖 여백분을 글줄 폭 비율로 환산
        off, tot = (ln['x'] * W - lx0), ln['w'] * W
        x0r, x1r = (x0r * (lx1 - lx0) - (-off)) / tot, (x1r * (lx1 - lx0) - (-off)) / tot
        x0r, x1r = min(max(x0r, 0), 1), min(max(x1r, 0), 1)
        if x1r - x0r > 0.01:
            found.append((li, x0r, x1r, 'fill'))
    # 전체 줄이 칠해진 오탐 방지(사진 그림자·접힌 면)는 아래에서 걸러낸다

# 줄 전체가 거의 다 잡힌 경우는 그림자·접힘으로 보고 버린다


def thin_segments(angles=(-5, -2.5, 0, 2.5, 5)):
    """페이지 전체에서 가늘고 가로로 긴 잉크 선분을 찾는다(밑줄·취소선).
    글줄 박스가 손글씨와 한데 묶여 틀어져도 되게 OCR 박스 대신 페이지 평균 글줄 높이(lh_g)를 기준으로 한다.
    각도(+-5도)마다 돌려 가로 커널로 열고, 세로로 긴 먹(글자 획)과 겹치는 비율이 낮은 것만 남긴다."""
    k = max(int(lh_g * 2.2), 24)
    tall_k = max(int(lh_g * 0.55), 6)
    base = ((dark > 45) | pen).astype(np.uint8)
    segs = []  # (xa, xb, yc) 원래 좌표
    cx, cy = W / 2, H / 2
    for ang in angles:
        r = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
        ri = cv2.getRotationMatrix2D((cx, cy), -ang, 1.0)
        mr = cv2.warpAffine(base, r, (W, H), flags=cv2.INTER_NEAREST) if ang else base
        op = cv2.morphologyEx(cv2.dilate(mr, np.ones((3, 1), np.uint8)), cv2.MORPH_OPEN, np.ones((1, k), np.uint8))
        tall = cv2.morphologyEx(mr, cv2.MORPH_OPEN, np.ones((tall_k, 1), np.uint8)) > 0
        n, lab, st, cen = cv2.connectedComponentsWithStats(op, connectivity=8)
        for i in range(1, n):
            x, y, w, h, area = st[i]
            if w < k or h > lh_g * 0.45:
                continue
            comp = lab[y:y + h, x:x + w] == i
            cols = comp.any(axis=0)
            if (tall[max(y - 2, 0):y + h + 2, x:x + w].any(axis=0) & cols).sum() > 0.45 * cols.sum():
                continue
            xs = np.array([[x, y + h / 2], [x + w, y + h / 2]], np.float32)
            if ang:
                xs = (cv2.transform(xs[None], ri)[0])
            segs.append((float(xs[:, 0].min()), float(xs[:, 0].max()), float(xs[:, 1].mean())))
    # 각도 중복 합치기: y 가 한 줄 높이 절반 안, x 가 겹치면 합친다
    segs.sort(key=lambda t: t[2])
    merged = []
    for sg in segs:
        for m_ in merged:
            if abs(m_[2] - sg[2]) < lh_g * 0.5 and sg[0] <= m_[1] and m_[0] <= sg[1]:
                m_[0], m_[1] = min(m_[0], sg[0]), max(m_[1], sg[1])
                break
        else:
            merged.append(list(sg))
    return merged


lh_g = float(np.median([l['h'] * H for l in lines if len(l['t']) >= 6] or [20]))
for xa, xb, yc in thin_segments():
    # 이 선분이 놓인 인쇄 글줄: 선분 y 가 글줄 박스(아래 0.4줄 높이 확장) 안인 것 중 가장 가까운 것
    best, bd = None, 1e9
    for li, ln in enumerate(lines):
        ly0, ly1 = ln['y'] * H, (ln['y'] + ln['h']) * H
        if ly0 - lh_g * 0.2 <= yc <= ly1 + lh_g * 0.4 and xa < (ln['x'] + ln['w']) * W and xb > ln['x'] * W:
            d = abs(yc - (ly0 + ly1) / 2)
            if d < bd:
                best, bd = li, d
    if best is None:
        continue
    ln = lines[best]
    L, Wd = ln['x'] * W, ln['w'] * W
    a2, b2 = max(xa - lh_g * 0.5, L), min(xb + lh_g * 0.5, L + Wd)  # 양끝을 반 글자 폭씩 보수적으로 넓힌다(끝 글자 포함)
    x0r, x1r = (a2 - L) / Wd, (b2 - L) / Wd
    if x1r - x0r > 0.03:
        found.append((best, x0r, x1r, 'underline'))

found = [f for f in found if f[2] - f[1] < 0.92]

# 같은 글줄에서 가깝게(1.5줄높이 이내) 끊긴 밑줄 조각은 한 선으로 합친다
ulf = sorted([f for f in found if f[3] == 'underline'], key=lambda f: (f[0], f[1]))
mg = []
for f in ulf:
    if mg and mg[-1][0] == f[0] and f[1] - mg[-1][2] <= 1.5 * lh_g / max(lines[f[0]]['w'] * W, 1):
        mg[-1] = (f[0], mg[-1][1], max(mg[-1][2], f[2]), 'underline')
    else:
        mg.append(f)
found = [f for f in found if f[3] != 'underline'] + mg
found.sort(key=lambda f: (f[0], f[1]))

# 같은 id 묶기: 앞 줄 구간이 줄 끝 근처에서 끝나고 다음 줄 구간이 줄 머리에서 시작하면 한 칠함
ids, nid = [], 0
for i, f in enumerate(found):
    gid = None
    for j in range(i):
        g = found[j]
        if f[3] == g[3] == 'fill' and f[0] - g[0] == 1 and g[2] > 0.85 and f[1] < 0.15:
            gid = ids[j]
    if gid is None:
        nid += 1
        gid = nid
    ids.append(gid)

res = []
for (li, a, b, kind), gid in zip(found, ids):
    t = lines[li]['t']
    ca, cb = char_pos(t, a), char_pos(t, b)
    ca, cb = int(round(ca)), int(round(cb))
    res.append({'id': gid, 'kind': kind, 'line': t, 'x0': round(a, 3), 'x1': round(b, 3), 'char_range': [ca, cb],
                'text_guess': t[ca:cb]})
json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print('overwrite', len(res), 'in', len(set(r['id'] for r in res)), 'marks')
if annot:
    for (li, a, b, kind), gid in zip(found, ids):
        ln = lines[li]
        X0, X1 = int((ln['x'] + a * ln['w']) * W), int((ln['x'] + b * ln['w']) * W)
        Y0, Y1 = int(ln['y'] * H), int((ln['y'] + ln['h']) * H)
        cv2.rectangle(img, (X0, Y0), (X1, Y1), (0, 0, 255) if kind == 'fill' else (255, 0, 0), 3)
        cv2.putText(img, str(gid), (X0, max(Y0 - 6, 20)), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
    cv2.imwrite(annot, img)
