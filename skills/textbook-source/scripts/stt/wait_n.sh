#!/bin/zsh
# 전사 N개 도달 / 큐 종료 / 배터리 12% 미만(방전 중) 중 하나면 끝난다
# 사용: wait_n.sh <N> [stt 폴더=stt]   파일명 r001.txt·v001.txt 꼴을 센다
N=$1; cd "${2:-stt}" || exit 1
while true; do
  c=$(ls | grep -cE '^[rv][0-9]+\.txt$')
  [ $c -ge $N ] && { echo "도달 $c"; exit 0; }
  grep -q ALL_FINISHED queue.log && { echo "큐 종료 $c"; exit 0; }
  pgrep -f scripts/stt/run.sh >/dev/null || { echo "큐 없음 $c"; exit 1; }
  b=$(pmset -g batt | grep -oE '[0-9]+%' | tr -d %)
  [ $b -lt 9 ] && { echo "배터리 $b%"; exit 3; }
  sleep 120
done
