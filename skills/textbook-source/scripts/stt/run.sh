#!/bin/bash
# 강의 mp4 를 mlx-whisper large-v3 로 재전사한다.
#
# ⚠️ 반드시 메인 세션에서 nohup 으로 띄워라. 서브에이전트 세션에서 돌리면
#    서브에이전트가 종료될 때 teardown 이 이 자식 프로세스를 같이 죽인다
#    (실제로 이 때문에 40분을 날렸다). 예:
#      nohup ./run.sh 239 211 192 > run.log 2>&1 &
#
# 왜 10분씩 쪼개는가:
#   72분짜리를 통으로 넣었더니 한 시간을 넘기면서 사실상 멈췄다(CPU 사용률이
#   36% → 2% 로 떨어짐). 긴 오디오에서 condition_on_previous_text 가 켜져 있으면
#   반복 루프에 빠져 진행이 죽는 알려진 증상이다. 그래서
#     ① 10분 단위로 잘라 넣고  ② --condition-on-previous-text False 로 끊는다.
#   덤으로 조각마다 결과가 떨어져 진행 상황이 눈에 보인다.
#
# 파일명이 macOS NFD 라 셸 글롭이 안 먹는다 → 파이썬으로 경로를 해석한다.
#
# 사용법: STT_SRC=<mp4 폴더> STT_OUT=<출력 폴더> STT_PROMPT="용어 목록" ./run.sh <영상id> [<영상id> ...]
#   또는  STT_PROMPT_FILE=<프롬프트 텍스트 파일 경로> 로 긴 용어 목록을 파일에서 읽어도 된다.
set -u

if [ -z "${STT_SRC:-}" ] || [ -z "${STT_OUT:-}" ] || [ "$#" -eq 0 ]; then
  cat >&2 <<USAGE
사용법: STT_SRC=<mp4 폴더> STT_OUT=<출력 폴더> STT_PROMPT="용어 목록" $0 <영상id> [<영상id> ...]
  STT_SRC          mp4 원본이 있는 폴더 (필수)
  STT_OUT          조각·전사 결과를 쓸 폴더 (필수, 없으면 생성)
  STT_PROMPT       --initial-prompt 로 줄 용어 목록 문자열
  STT_PROMPT_FILE  용어 목록이 길면 파일 경로로 대신 줘도 된다 (STT_PROMPT 보다 우선)
  <영상id>...      파일명 앞자리로 찾을 영상 번호들 (예: 239 211 192)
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
CHUNK=600   # 10분
mkdir -p "$OUT"
cd "$OUT" || exit 1

for n in "$@"; do
  if [ -f "${n}.txt" ]; then echo "SKIP $n (이미 있음)"; continue; fi
  f=$(python3 -c "
import os,sys
d,n=sys.argv[1],sys.argv[2]
for x in sorted(os.listdir(d)):
    if x.startswith(n) and x.endswith('.mp4'):
        print(os.path.join(d,x)); break
" "$SRC" "$n")
  [ -z "$f" ] && { echo "NOFILE $n"; continue; }

  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f" | cut -d. -f1)
  echo "START $n ($((dur/60))분) $(date +%H:%M:%S)"
  mkdir -p "part_$n"   # 기존 조각을 지우지 않는다 (중단 후 재개 대비)

  i=0; ss=0
  while [ "$ss" -lt "$dur" ]; do
    idx=$(printf "%03d" $i)
    if [ -f "part_$n/${idx}.txt" ]; then
      echo "  · $n 조각 $idx 건너뜀(이미 있음)"
      i=$((i+1)); ss=$((ss+CHUNK)); continue
    fi
    ffmpeg -nostdin -v error -y -ss "$ss" -t "$CHUNK" -i "$f" \
           -ac 1 -ar 16000 "part_$n/${idx}.wav" || break
    mlx_whisper "part_$n/${idx}.wav" --model mlx-community/whisper-large-v3-mlx \
        --language ko --output-format txt --output-dir "part_$n" --output-name "$idx" \
        --initial-prompt "$PROMPT" --condition-on-previous-text False >/dev/null 2>&1
    if [ -f "part_$n/${idx}.txt" ]; then
      echo "  · $n 조각 $idx 완료 ($((ss/60))분~) $(date +%H:%M:%S)"
      rm -f "part_$n/${idx}.wav"
    else
      echo "  ! $n 조각 $idx 실패"
    fi
    i=$((i+1)); ss=$((ss+CHUNK))
  done

  cat "part_$n"/*.txt > "${n}.txt" 2>/dev/null
  if [ -s "${n}.txt" ]; then
    echo "DONE $n $(date +%H:%M:%S) → $(wc -c <"${n}.txt")바이트"
    rm -rf "part_$n"
  else
    echo "FAIL $n"
  fi
done
echo "ALL_FINISHED $(date +%H:%M:%S)"
