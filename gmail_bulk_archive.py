#!/usr/bin/env python3
"""Gmail 30일 이상 메일 → 보관 일괄 이동"""
import imaplib, ssl, subprocess, os, re
from datetime import datetime, timedelta

with open(os.path.expanduser('~/.config/himalaya/config.toml')) as f:
    config = f.read()
host = re.search(r'backend\.host\s*=\s*"([^"]+)', config).group(1)
port = int(re.search(r'backend\.port\s*=\s*(\d+)', config).group(1))
email = re.search(r'email\s*=\s*"([^"]+)', config).group(1)
auth_cmd = re.search(r'backend\.auth\.cmd\s*=\s*"([^"]+)', config).group(1)

password = subprocess.check_output(auth_cmd, shell=True, text=True).strip()
ctx = ssl.create_default_context()
conn = imaplib.IMAP4_SSL(host, port, ssl_context=ctx)
conn.login(email, password)
conn.select('INBOX')

cutoff = (datetime.now() - timedelta(days=30)).strftime('%d-%b-%Y')
resp, data = conn.search(None, f'BEFORE {cutoff}')
ids = data[0].split()
total = len(ids)
print(f'Moving {total} old emails to 보관...')

moved = 0
target = '&Ym9y6LS-'  # UTF-7 for '보관'
errors = 0

for i, mid in enumerate(ids):
    try:
        conn.copy(mid, target)
        conn.store(mid, '+FLAGS', '\\Deleted')
        if i % 50 == 49:
            conn.expunge()
        moved += 1
        if moved % 200 == 0:
            print(f'Progress: {moved}/{total}')
    except Exception as e:
        errors += 1
        if errors > 5:
            print(f'Too many errors, stopping at {moved}/{total}')
            break

conn.expunge()
conn.close()
conn.logout()
print(f'DONE! {moved}/{total} archived ({errors} errors)')
