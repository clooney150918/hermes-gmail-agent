#!/usr/bin/env python3
"""백로그 규칙 기반 분류 + 라벨링"""
import subprocess, json, sys, re

def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)

def classify(subject, from_addr):
    """Rule-based classification for backlog emails"""
    s = (subject + ' ' + from_addr).lower()
    
    # 금융/결제
    if re.search(r'청구|결제|승인.*카드|invoice|billing|payment|영수증|이체|입금|출금|현금영수증|세금계산서|vat|부가세', s):
        if re.search(r'볼타|volta', s):
            return '금융결제'  # 볼타 결제 알림
        if re.search(r'aws|google cloud|azure|digitalocean|vultr|cloudflare', s):
            return '금융결제'  # 클라우드 청구
        return '금융결제'
    
    # Action Needed (urgent keywords)
    if re.search(r'긴급|urgent|마감|due\s*today|deadline|승인.*요청|서명.*요청|확인.*필수', s):
        return 'Action Needed'
    
    # 업무
    if re.search(r'계약|미팅|회의|제안|견적|시공|프로젝트|project|발주|주문|배송|납품|meeting|agenda|협력|협업|파트너|partner|nda|mou|계약서|청약', s):
        return '업무'
    
    # Known newsletter/social/promo senders → 보관
    if re.search(r'linkedin|facebook|instagram|twitter|medium|substack|techcrunch|hackernews|producthunt|quora|reddit', s):
        return '보관'
    if re.search(r'noreply|no-reply|newsletter|unsubscribe|광고|advertisement', s):
        return '보관'
    if re.search(r'github.*notification|gitlab|bitbucket|jira|slack|discord|notion', s):
        return '보관'
    
    # Everything else → 보관 (safer for backlog)
    return '보관'

# Fetch all remaining inbox emails
print('Fetching inbox...')
all_msgs = []
for page in range(1, 30):
    try:
        out = run(f'/root/.local/bin/himalaya envelope list --folder INBOX --page {page} --page-size 50 --output json')
        batch = json.loads(out)
        if not batch:
            break
        all_msgs.extend(batch)
    except:
        break

print(f'Fetched {len(all_msgs)} emails')

# Classify
counts = {'Action Needed': 0, '업무': 0, '금융결제': 0, '보관': 0}
actions = []  # (msg_id, label, action)

for m in all_msgs:
    subject = m.get('subject', '')
    from_addr = m.get('from', {}).get('addr', '')
    mid = m['id']
    label = classify(subject, from_addr)
    counts[label] += 1
    
    if label == '보관':
        actions.append(('archive', mid))
    else:
        actions.append(('label', mid, label))

print(f'Classification: {counts}')

# Apply labels in batches
batch_size = 50
processed = 0
for i in range(0, len(actions), batch_size):
    batch = actions[i:i+batch_size]
    
    # Split by action type
    archives = [a[1] for a in batch if a[0] == 'archive']
    labels = [a for a in batch if a[0] == 'label']
    
    if archives:
        cmd = ['/root/.local/bin/himalaya', 'message', 'move', '보관'] + archives
        subprocess.run(cmd, capture_output=True, timeout=60)
    
    for a in labels:
        _, mid, label = a
        cmd = ['/root/.local/bin/himalaya', 'message', 'copy', label, mid]
        subprocess.run(cmd, capture_output=True, timeout=15)
    
    processed += len(batch)
    print(f'{processed}/{len(actions)}')

print('DONE!')
print(f'Final: Action Needed={counts["Action Needed"]}, 업무={counts["업무"]}, 금융결제={counts["금융결제"]}, 보관={counts["보관"]}')
