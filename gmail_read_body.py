#!/usr/bin/env python3
"""Gmail 메일 본문 읽기 유틸리티 — himalaya message read 기반

Usage:
  python3 gmail_read_body.py <msg_id> [msg_id...]                  # plain text (INBOX)
  python3 gmail_read_body.py <msg_id> --folder "Action Needed"     # 특정 폴더
  python3 gmail_read_body.py <msg_id> --json                       # JSON
  python3 gmail_read_body.py <msg_id> --preview 200                # N자 미리보기
  echo '[{"id":1,"folder":"업무"},...]' | python3 gmail_read_body.py --stdin
"""
import subprocess, json, sys, os, argparse, re

HIMALAYA = os.path.expanduser('~/.local/bin/himalaya')


def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)


def read_body(msg_id, folder='INBOX'):
    """himalaya로 메일 본문 읽기"""
    try:
        raw = run(f'{HIMALAYA} message read -f "{folder}" --preview {msg_id}')
        return _parse_body(raw)
    except subprocess.CalledProcessError:
        return {'error': f'메일 {msg_id} 읽기 실패', 'body': ''}


def _parse_body(raw_text):
    """himalaya message read 출력에서 본문만 추출 + HTML 정리"""
    lines = raw_text.strip().split('\n')
    body_lines = []
    header_done = False

    for line in lines:
        if not header_done:
            if line.strip() == '':
                header_done = True
            continue
        # Skip himalaya separators
        if re.match(r'^---+\s*$', line.strip()):
            continue
        body_lines.append(line)

    body = '\n'.join(body_lines).strip()

    # Strip HTML part markers and tags for cleaner text
    body = re.sub(r'<#part[^>]*>', '', body)
    body = re.sub(r'<#/part>', '', body)
    # Decode common HTML entities
    body = body.replace('&#064;', '@').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    # Collapse excessive whitespace (but preserve line breaks)
    body = re.sub(r'[ \t]{3,}', '  ', body)
    # Remove empty leading/trailing lines
    body = body.strip()

    return {
        'body': body,
        'length': len(body),
        'lines': len(body_lines),
    }


def main():
    parser = argparse.ArgumentParser(description='Gmail 메일 본문 읽기')
    parser.add_argument('ids', nargs='*', help='메시지 ID(들)')
    parser.add_argument('--json', action='store_true', help='JSON 출력')
    parser.add_argument('--preview', type=int, default=0, help='미리보기 문자 수')
    parser.add_argument('--folder', default='INBOX', help='폴더명 (기본: INBOX)')
    parser.add_argument('--stdin', action='store_true', help='stdin에서 JSON 배열 읽기 ([{"id":1,"folder":"폴더"},...])')
    args = parser.parse_args()

    if args.stdin:
        items = json.loads(sys.stdin.read())
    else:
        items = [{'id': str(i), 'folder': args.folder} for i in args.ids]

    results = {}
    for item in items:
        mid = str(item['id']) if isinstance(item, dict) else str(item)
        folder = item.get('folder', args.folder) if isinstance(item, dict) else args.folder
        result = read_body(mid, folder)
        results[mid] = result

    if args.preview > 0:
        for mid, r in results.items():
            if r.get('body'):
                r['body'] = r['body'][:args.preview] + ('...' if len(r['body']) > args.preview else '')

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for mid, r in results.items():
            print(f'=== 메일 #{mid} ===')
            if r.get('error'):
                print(f'오류: {r["error"]}')
            else:
                print(r['body'])
            print()


if __name__ == '__main__':
    main()
