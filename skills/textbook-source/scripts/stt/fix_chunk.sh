#!/bin/bash
# 정체된 조각 하나만 다시 뽑는다. 10분 조각에서도 멈추는 사례가 나와(211/005, 2시간 정체)
# 5분으로 더 쪼개서 돌린다.
#
# 사용법: STT_SRC=<mp4 폴더> STT_OUT=<출력 폴더> STT_PROMPT="용어 목록" ./fix_chunk.sh <번호> <조각idx>
#   (run.sh 와 같은 환경변수를 쓴다. STT_PROMPT_FILE 로 파일에서 읽어도 된다.)
set -eu

if [ -z "${STT_SRC:-}" ] || [ -z "${STT_OUT:-}" ] || [ "$#" -ne 2 ]; then
  cat >&2 <<USAGE
사용법: STT_SRC=<mp4 폴더> STT_OUT=<출력 폴더> STT_PROMPT="용어 목록" $0 <영상id> <조각idx>
  run.sh 와 같은 환경변수(STT_SRC/STT_OUT/STT_PROMPT 또는 STT_PROMPT_FILE)를 그대로 쓴다.
USAGE
  exit 1
fi

SRC="$STT_SRC"
OUT="$STT_OUT"
if [ -n "${STT_PROMPT_FILE:-}" ]; then
  PROMPT=$(cat "$STT_PROMPT_FILE")
else
  PROMPT="${STT_PROMPT:-}"
fi
n="$1"; idx="$2"; CHUNK=600; HALF=300
cd "$OUT"
f=$(python3 -c "
import os,sys
d,n=sys.argv[1],sys.argv[2]
for x in sorted(os.listdir(d)):
    if x.startswith(n) and x.endswith('.mp4'): print(os.path.join(d,x)); break
" "$SRC" "$n")
mkdir -p "part_$n"   # 성공 후 run.sh 가 조각 폴더를 지운다
base=$(( 10#$idx * CHUNK ))
for h in 0 1; do
  ss=$(( base + h*HALF ))
  tag="${idx}_$h"
  ffmpeg -nostdin -v error -y -ss "$ss" -t "$HALF" -i "$f" -ac 1 -ar 16000 "part_$n/${tag}.wav"
  mlx_whisper "part_$n/${tag}.wav" --model mlx-community/whisper-large-v3-mlx --language ko \
     --output-format txt --output-dir "part_$n" --output-name "$tag" \
     --initial-prompt "$PROMPT" --condition-on-previous-text False >/dev/null 2>&1
  [ -f "part_$n/${tag}.txt" ] && echo "  · 재작업 $n/$tag 완료 $(date +%H:%M:%S)" || echo "  ! 재작업 $n/$tag 실패"
  rm -f "part_$n/${tag}.wav"
done
