#!/bin/bash
# 정본 락: 잠긴 책의 chapters/*.md 원고 수정을 막는다. 잠긴 책 목록 = .claude/skills/textbook-rules/assets/canon-lock.txt (한 줄에 책 하나, # 주석)
LIST="${CLAUDE_PROJECT_DIR:-.}/.claude/skills/textbook-rules/assets/canon-lock.txt"
[ -f "$LIST" ] || exit 0
input=$(cat)
tool=$(printf '%s' "$input" | jq -r '.tool_name // empty')
books=$(grep -v '^#' "$LIST" | sed '/^[[:space:]]*$/d' | paste -sd'|' -)
[ -n "$books" ] || exit 0
pat="claudedocs/(${books})/chapters/[^ \"']*\.md"
deny() { printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"정본 락(%s): 원고 수정 금지. 해제는 사용자 지시로 .claude/skills/textbook-rules/assets/canon-lock.txt에서 책을 뺀다."}}' "$books"; exit 0; }
case "$tool" in
  Edit|Write|MultiEdit|NotebookEdit)
    f=$(printf '%s' "$input" | jq -r '.tool_input.file_path // .tool_input.notebook_path // empty')
    printf '%s' "$f" | grep -Eq "$pat" && deny ;;
  Bash)
    c=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
    if printf '%s' "$c" | grep -Eq "claudedocs/(${books})/chapters|(${books})/chapters"; then
      printf '%s' "$c" | grep -Eq "sed[[:space:]]+-i|perl[[:space:]]+-[a-z]*i|>[^&]|\btee\b|\bmv\b|\brm\b|\bcp\b|chmod[[:space:]]+[ugoa]*\+w|git[[:space:]]+(checkout|restore|reset)" && deny
    fi ;;
esac
exit 0
