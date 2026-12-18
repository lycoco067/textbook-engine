#!/usr/bin/env bash
# 견본 책 하나: 고치기 전 원고를 커밋하고, 사용자가 손으로 고친 원고로 덮어쓴다. kit의 skills/는 실행 프로젝트 .claude/skills/에 있어야 한다.
set -eu
D="$(dirname "$0")/files"
mkdir -p claudedocs/sample/chapters
cp "$D/base/01_first-steps.md" claudedocs/sample/chapters/
git init -q . 2>/dev/null || true
git add claudedocs && git -c user.email=eval@example.com -c user.name=eval commit -qm "고치기 전 원고"
cp "$D/edited/01_first-steps.md" claudedocs/sample/chapters/
