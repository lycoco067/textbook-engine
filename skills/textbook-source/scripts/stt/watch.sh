#!/bin/zsh
# 전사 큐 감시: 완료=0, 프로세스 죽음=1, 30분 정체=2
# 사용: watch.sh [로그=stt/queue.log]
LOG=${1:-stt/queue.log}
while true; do
  grep -q ALL_FINISHED "$LOG" && exit 0
  pgrep -f scripts/stt/run.sh >/dev/null || { echo "큐 프로세스 없음"; exit 1; }
  age=$(( $(date +%s) - $(stat -f %m "$LOG") ))
  [ $age -gt 1800 ] && { echo "로그 ${age}초 정체"; tail -3 "$LOG"; exit 2; }
  sleep 300
done
