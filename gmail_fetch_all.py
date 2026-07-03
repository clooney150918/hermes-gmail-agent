#!/usr/bin/env python3
"""Gmail inbox 전체 메일 수집기 (백로그 정리용)"""
import subprocess, json, sys

def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)

all_msgs = []
page = 1
while page <= 20:  # max 20 pages = ~400 emails
    try:
        out = run(f'himalaya envelope list --folder INBOX --page {page} --page-size 50 --output json')
        batch = json.loads(out)
        if not batch:
            break
        all_msgs.extend(batch)
        page += 1
    except:
        break

output = []
for m in all_msgs:
    output.append({
        'id': m['id'],
        'flags': m.get('flags', []),
        'from': m.get('from', {}).get('name', '') + ' <' + m.get('from', {}).get('addr', '') + '>',
        'from_addr': m.get('from', {}).get('addr', ''),
        'subject': m.get('subject', ''),
        'date': m.get('date', ''),
        'has_attachment': m.get('has_attachment', False),
    })

print(json.dumps({'total': len(output), 'emails': output}, ensure_ascii=False, indent=2))
