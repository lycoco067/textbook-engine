#!/usr/bin/env bash
# 쌍을 뽑고 갈래·룰까지 채워 둔 상태(pairs.json)에서 시작한다. kit의 skills/는 실행 프로젝트 .claude/skills/에 있어야 한다.
set -eu
D="$(dirname "$0")/files"
mkdir -p claudedocs/sample/chapters claudedocs/sample/_edit/learn
cp "$D/base.md" claudedocs/sample/chapters/01_first-steps.md
git init -q . 2>/dev/null || true
git add claudedocs && git -c user.email=eval@example.com -c user.name=eval commit -qm "고치기 전 원고"
cp "$D/edited.md" claudedocs/sample/chapters/01_first-steps.md
cp "$D/pairs.json" claudedocs/sample/_edit/learn/pairs.json
