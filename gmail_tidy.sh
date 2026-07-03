#!/usr/bin/env bash
set -euo pipefail
# 대표님 요청: 메일 관련 Telegram 보고는 하지 않는다.
# 자동정리는 유지하되 stdout을 비워 cron no_agent 작업이 조용히 끝나게 한다.
GMAIL_TIDY_SILENT=1 python3 "$HOME/.hermes/scripts/gmail_batch_cleanup.py" >/dev/null
