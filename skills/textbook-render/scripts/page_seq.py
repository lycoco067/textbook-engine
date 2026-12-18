"""쪽번호 연속성 관문(2026-12-08): 합본 PDF의 바닥 쪽번호가 1씩 늘지 않는 곳을 찾는다.
부활 책에서 사용자가 열어 둔 PDF를 미리보기가 다시 저장하며 95쪽이 통째로 빠진 일이 있었다(Producer=Quartz)."""
import re
import subprocess
import sys


def gaps(pdf):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    prev, bad = None, []
    for i, pg in enumerate(t.split('\f'), 1):
        L = [l.strip() for l in pg.splitlines() if l.strip()]
        m = re.fullmatch(r'(\d+)', L[-1]) if L else None
        if not m:
            continue
        x = int(m.group(1))
        if prev is not None and x != prev + 1:
            bad.append((i, prev, x))
        prev = x
    return bad


def resaved(pdf):  # 미리보기 등이 다시 저장한 흔적
    out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    return 'Quartz' in out


if __name__ == '__main__':
    b = gaps(sys.argv[1])
    print('[쪽 관문]', '✅ 쪽번호 끊김 0' if not b else f'❌ 끊김 {b} (PDF쪽, 앞 번호, 뒤 번호)')
    sys.exit(1 if b else 0)
