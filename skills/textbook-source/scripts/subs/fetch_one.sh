#!/bin/bash
# 영상 하나 자막 받기. $1 = tag, $2 = id, $3 = mode(manual|auto)
# OUT(기본: 현재 폴더) 아래 vtt/ 에 쓴다. 자동자막은 ko-orig(원어 자동자막)로 받는다.
tag=$1; id=$2; mode=$3
cd "${OUT:-.}" || exit 1; mkdir -p vtt
if [ "$mode" = manual ]; then
  yt-dlp --skip-download --write-subs --sub-langs ko --sub-format vtt \
         -o "vtt/${tag}_%(id)s.%(ext)s" "https://youtu.be/$id" >/dev/null 2>&1
else
  yt-dlp --skip-download --write-auto-subs --sub-langs ko-orig --sub-format vtt \
         -o "vtt/${tag}_%(id)s.%(ext)s" "https://youtu.be/$id" >/dev/null 2>&1
fi
f=$(ls vtt/${tag}_${id}*.vtt 2>/dev/null | head -1)
if [ -z "$f" ]; then echo "FAIL $tag $id"; exit 1; fi
echo "OK $tag $id $(basename "$f")"
