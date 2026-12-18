#!/bin/bash
# 이미 낸 책 폴더들에서 유튜브 영상 ID(11자) 후보를 전부 모아 stdout에 낸다.
# 사용: published_ids.sh > ids.txt ; cut -f1 후보.tsv | grep -xFf ids.txt   → 겹치는 ID
# 책 폴더 목록은 claudedocs/ 아래 book.conf·00_영상목록.md·chapters/ 가 있는 폴더. 새 책을 내면 BOOKS에 추가.
cd "${CLAUDEDOCS:-claudedocs}" || exit 1
BOOKS=${BOOKS:-}   # 이미 낸 책 폴더 이름들(공백 구분). 예: BOOKS="책A 책B"
[ -z "$BOOKS" ] && { echo "BOOKS 환경변수에 책 폴더 이름을 공백으로 넣어라. 예: BOOKS=\"책A 책B\" $0 ..." >&2; exit 1; }
for d in $BOOKS; do
  [ -d "$d" ] || continue
  find "$d" -type f \( -name '*.md' -o -name '*.tsv' -o -name '*.conf' -o -name '*.json' -o -name '*.txt' -o -name '*.html' -o -name '*.srt' -o -name '*.vtt' -o -name '*.sbv' \) -not -path '*venv*' -size -3M -print0 | xargs -0 cat 2>/dev/null | grep -oE "[A-Za-z0-9_-]{11}"
  find "$d" -not -path '*venv*' | grep -oE "[A-Za-z0-9_-]{11}"
done | sort -u
