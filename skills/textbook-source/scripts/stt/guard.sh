#!/bin/zsh
# 전사 큐 감시 + 배터리 보호. 배터리 LOW% 이하면 일시정지 → HIGH% 충전 후 재개.
# 종료: 0=큐 전부 끝, 2=정지 아닌데 로그 40분 멈춤
# 사용: guard.sh [LOW=14] [HIGH=30]   작업 폴더(stt/queue.log 가 있는 곳)에서 실행
LOW=${1:-14}; HIGH=${2:-30}
alive() { pgrep -f 'stt/run.sh' >/dev/null || pgrep -f 'transcribe_list.sh' >/dev/null; }
while alive; do
  b=$(pmset -g batt | grep -oE '[0-9]+%' | tr -d %)
  if [ "$b" -le "$LOW" ]; then
    P=$(pgrep -f mlx_whisper | head -1)
    [ -n "$P" ] && kill -STOP $P && echo "PAUSED $(date +%H:%M) batt=$b%"
    while [ "$(pmset -g batt | grep -oE '[0-9]+%' | tr -d %)" -lt "$HIGH" ]; do sleep 120; done
    [ -n "$P" ] && kill -CONT $P && echo "RESUMED $(date +%H:%M)"
    touch stt/.guard_resumed
  fi
  L=$(ls -t stt/queue.log stt/queue_2차.log stt/.guard_resumed 2>/dev/null | head -1)
  [ $(( $(date +%s) - $(stat -f %m "$L") )) -gt 2400 ] && { echo "STALE $(date +%H:%M)"; exit 2; }
  sleep 120
done
echo "ALL_DONE $(date +%H:%M)"
