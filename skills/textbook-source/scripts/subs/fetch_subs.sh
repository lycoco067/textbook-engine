#!/bin/bash
# 자막 수집. 수동자막 우선, 없으면 자동자막. 재개 가능(있으면 건너뜀).
# 사용: fetch_subs.sh <책 폴더> [ids 파일=refs/ids.txt]   ids 파일 한 줄 = "<장번호> <영상ID>"
ROOT="${1:?책 폴더}"; IDS="${2:-refs/ids.txt}"
cd "$ROOT" || exit 1
while read -r n id; do
  [ -z "$id" ] && continue
  out="stt/${n}_${id}"
  if ls "${out}"*.vtt >/dev/null 2>&1; then echo "SKIP $n $id"; continue; fi
  echo "=== $n $id"
  yt-dlp --skip-download --write-subs --write-auto-subs \
         --sub-langs "ko" --sub-format vtt \
         -o "${out}.%(ext)s" --no-warnings "https://youtu.be/$id" 2>&1 | tail -3
  sleep 2
done < "$IDS"
echo "=== DONE"
ls stt | wc -l
