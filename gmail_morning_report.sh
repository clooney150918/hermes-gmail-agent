#!/usr/bin/env bash
set -euo pipefail
BIN="$HOME/.local/bin/himalaya"

JSON="$($BIN envelope list --folder "중요" --output json --page-size 10 2>/dev/null || echo '[]')"
COUNT=$(printf '%s' "$JSON" | jq 'length')

if [ "$COUNT" -eq 0 ]; then
  echo "[아침 9시 메일 보고] 중요 메일이 없습니다."
  exit 0
fi

echo "[아침 9시 메일 보고] 중요 메일 ${COUNT}건"
printf '%s' "$JSON" | jq -r '.[] | "- [ID:\(.id)] \(.date) | \(.from.addr) | \(.subject)"'
