#!/usr/bin/env python3
"""Gmail 최근 24시간 메일 수집기 — Himalaya JSON 출력 파싱"""
import subprocess, json, sys, os
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
SINCE = (datetime.now(KST) - timedelta(hours=24)).strftime('%Y-%m-%d')

def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)

# Fetch recent unread + recent read from INBOX
# Himalaya does not have a "newer_than" filter natively,
# so we fetch enough pages and filter by date.
MAX_PAGES = 10          # Safety cap: 10 pages = 200 emails max
PAGE_SIZE = 20

all_msgs = []
page = 1
while page <= MAX_PAGES:
    try:
        out = run(f'himalaya envelope list --folder INBOX --page {page} --page-size {PAGE_SIZE} --output json')
        batch = json.loads(out)
        if not batch:
            break          # Empty page = no more emails
        all_msgs.extend(batch)
        page += 1
    except:
        break

# Filter: last 24 hours (KST)
cutoff = datetime.now(KST) - timedelta(hours=24)
recent = []
for m in all_msgs:
    date_str = m.get('date', '')
    parsed = False
    # Try multiple himalaya date formats
    for fmt in [
        '%Y-%m-%dT%H:%M:%S%z',      # ISO with tz: 2026-07-01T09:30:00+09:00
        '%Y-%m-%dT%H:%M:%S',         # ISO without tz
        '%Y-%m-%d %H:%M%z',          # Space-separated with tz: 2026-07-01 09:30+09:00
        '%Y-%m-%d %H:%M:%S%z',       # Space-separated with seconds+tz
        '%Y-%m-%d %H:%M:%S',         # Space-separated, no tz
    ]:
        try:
            msg_date = datetime.strptime(date_str, fmt)
            if msg_date.tzinfo is None:
                msg_date = msg_date.replace(tzinfo=KST)
            parsed = True
            break
        except ValueError:
            continue
    if not parsed:
        # Conservative: skip emails we can't date-parse
        # (prevents stale emails from being misclassified)
        continue
    if msg_date >= cutoff:
        recent.append(m)

# Output simplified JSON for LLM consumption
output = []
for m in recent:
    output.append({
        'id': m['id'],
        'flags': m.get('flags', []),
        'from': (m.get('from', {}).get('name') or '') + ' <' + (m.get('from', {}).get('addr') or '') + '>',
        'from_addr': m.get('from', {}).get('addr', ''),
        'subject': m.get('subject', ''),
        'date': m.get('date', ''),
        'has_attachment': m.get('has_attachment', False),
    })

print(json.dumps({
    'total': len(output),
    'since': SINCE,
    'emails': output,
}, ensure_ascii=False, indent=2))
