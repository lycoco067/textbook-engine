"""손교정 사진에서 인출선(사선·긴 선)을 찾아 '시작점(인쇄 글줄 어디서 뽑혔나) → 끝(손글씨 쪽)' 쌍을 낸다.

사용: python3 -I handcorr_strokes.py <photo> <out_json> [annot_jpg] [cache_dir]
출력 JSON: [{"start":{"x","y","line","pos"}, "end":{"x","y"}, "len"}...]  (x,y 는 0~1 정규화)
  start.line = 시작점 아래/위에 닿은 인쇄 글줄 OCR 텍스트, start.pos = 그 줄 안 가로 위치(0~1, 글자 사이를 가늠하는 값).
  선이 하나도 안 잡히면 [] → 판독은 q 에 "자리 추정"을 적는다(rules/30_author-patterns.md).
한계: 후보를 내는 도구다. 시작점 바로 앞뒤 글자는 사진을 보고 확정한다.
"""
import hashlib
import json
import math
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
if img.shape[1] > img.shape[0]:  # 옆으로 찍힌 사진은 세운다(보드와 같은 방향)
    img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    photo = os.path.join(cache, 'rot_' + hashlib.md5(photo.encode()).hexdigest() + '.jpg')
    cv2.imwrite(photo, img)
H0, W0 = img.shape[:2]
sc = 1500 / W0 if W0 > 1500 else 1.0
if sc < 1:
    img = cv2.resize(img, (1500, int(H0 * sc)))
H, W = img.shape[:2]
lines = ocr(photo)  # [{t,x,y,w,h}] 정규화, y 는 위가 0

gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
ink = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                            cv2.THRESH_BINARY_INV, 41, 12)
ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
segs = cv2.HoughLinesP(ink, 1, np.pi / 360, threshold=60, minLineLength=int(W * 0.07), maxLineGap=int(W * 0.012))
cands = []
for s in (segs if segs is not None else []):
    x1, y1, x2, y2 = map(float, s[0])
    ang = abs(math.degrees(math.atan2(y2 - y1, x2 - x1)))
    ang = min(ang, 180 - ang)             # 0=가로 90=세로
    if ang < 12 or x1 < W * 0.02 and x2 < W * 0.02:   # 가로선(밑줄·글줄)·스프링 쪽 제외
        continue
    cands.append((x1, y1, x2, y2, math.hypot(x2 - x1, y2 - y1)))


def merge(c):  # 같은 선이 조각난 것을 이어 붙인다(방향이 비슷하고 끝이 가까운 것)
    c = sorted(c, key=lambda s: -s[4])
    out = []
    for s in c:
        for o in out:
            a1 = math.atan2(s[3] - s[1], s[2] - s[0])
            a2 = math.atan2(o[3] - o[1], o[2] - o[0])
            if abs(math.sin(a1 - a2)) < 0.12 and min(
                    math.hypot(s[i] - o[j], s[i + 1] - o[j + 1]) for i in (0, 2) for j in (0, 2)) < W * 0.03:
                pts = [(s[0], s[1]), (s[2], s[3]), (o[0], o[1]), (o[2], o[3])]
                far = max(((p, q) for p in pts for q in pts), key=lambda pq: math.hypot(pq[0][0] - pq[1][0], pq[0][1] - pq[1][1]))
                o[0], o[1], o[2], o[3] = far[0][0], far[0][1], far[1][0], far[1][1]
                o[4] = math.hypot(o[2] - o[0], o[3] - o[1])
                break
        else:
            out.append(list(s))
    return out


def nearest_line(x, y):
    """(x,y 픽셀)에서 가장 가까운 인쇄 글줄과 그 줄 안 가로 위치. 글줄 박스에 닿으면 거리 0."""
    best = None
    for ln in lines:
        lx0, ly0, lx1, ly1 = ln['x'] * W, ln['y'] * H, (ln['x'] + ln['w']) * W, (ln['y'] + ln['h']) * H
        dx = max(lx0 - x, 0, x - lx1)
        dy = max(ly0 - y, 0, y - ly1)
        d = math.hypot(dx, dy)
        if len(ln['t']) >= 6 and (best is None or d < best[0]):
            best = (d, ln, (min(max(x, lx0), lx1) - lx0) / max(lx1 - lx0, 1))
    return best


res = []
for x1, y1, x2, y2, L in merge(cands):
    if L < W * 0.1:
        continue
    # 시작점 = 인쇄 글줄에 더 가까이 닿은 끝, 끝 = 반대쪽(손글씨 쪽)
    a, b = nearest_line(x1, y1), nearest_line(x2, y2)
    if a is None or b is None:
        continue
    (sx, sy, ex, ey, st) = (x1, y1, x2, y2, a) if a[0] <= b[0] else (x2, y2, x1, y1, b)
    if st[0] > W * 0.02:   # 글줄에 안 닿는 선(여백 낙서·페이지 가장자리)은 시작점으로 보지 않는다
        continue
    res.append({'start': {'x': round(sx / W, 4), 'y': round(sy / H, 4), 'line': st[1]['t'], 'pos': round(st[2], 3)},
                'end': {'x': round(ex / W, 4), 'y': round(ey / H, 4)}, 'len': round(L / W, 3)})
json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print('strokes', len(res))
if annot:
    for i, r in enumerate(res, 1):
        p0 = (int(r['start']['x'] * W), int(r['start']['y'] * H))
        p1 = (int(r['end']['x'] * W), int(r['end']['y'] * H))
        cv2.line(img, p0, p1, (0, 0, 224), 3)
        cv2.circle(img, p0, 12, (0, 160, 0), 3)
        cv2.putText(img, str(i), (p0[0] + 14, p0[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 224), 3)
    cv2.imwrite(annot, img)
