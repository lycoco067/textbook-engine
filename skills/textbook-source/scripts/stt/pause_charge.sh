#!/bin/zsh
# 배터리 보호: 전사 일시정지 → 목표% 충전 → 재개
TARGET=${1:-30}
P=$(pgrep -f mlx_whisper | head -1)
[ -z "$P" ] && { echo "no whisper"; exit 1; }
kill -STOP $P; echo "PAUSED $P $(date +%H:%M)"
while true; do
  b=$(pmset -g batt | grep -oE '[0-9]+%' | tr -d %)
  [ "$b" -ge "$TARGET" ] && break
  sleep 120
done
kill -CONT $P; echo "RESUMED $P $(date +%H:%M) batt=$b%"
