#!/usr/bin/env python3
"""Gmail 답장 유틸리티 — himalaya 기반

두 가지 모드:
  1. --read   : 메일 본문을 읽어 LLM 답장 초안 작성을 위한 컨텍스트로 출력
  2. --send   : 사용자 승인된 답장을 실제 발송

Usage:
  python3 gmail_reply.py --read <msg_id> --folder "Action Needed"
  python3 gmail_reply.py --read <msg_id> --folder "Action Needed" --json
  python3 gmail_reply.py --send <msg_id> --folder "Action Needed" --body "답장 내용"
"""
import subprocess, json, sys, os, argparse, re

HIMALAYA = os.path.expanduser('~/.local/bin/himalaya')


def run(cmd, check=True):
    if check:
        return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def read_email_for_reply(msg_id, folder='INBOX'):
    """답장 작성을 위한 메일 컨텍스트 읽기"""
    try:
        raw = run(f'{HIMALAYA} message read -f "{folder}" --preview {msg_id}')
    except subprocess.CalledProcessError as e:
        return {'error': f'메일 읽기 실패: {e}', 'msg_id': msg_id}

    # Parse headers and body
    lines = raw.strip().split('\n')
    headers = {}
    body_lines = []
    in_body = False

    for line in lines:
        if not in_body:
            if line.strip() == '':
                in_body = True
                continue
            # Parse header
            if ':' in line:
                key, val = line.split(':', 1)
                headers[key.strip().lower()] = val.strip()
        else:
            if not re.match(r'^---+\s*$', line.strip()):
                body_lines.append(line)

    body = '\n'.join(body_lines).strip()
    # Clean HTML
    body = re.sub(r'<#part[^>]*>', '', body)
    body = re.sub(r'<#/part>', '', body)
    body = re.sub(r'<[^>]+>', ' ', body)  # Strip all HTML tags
    body = body.replace('&#064;', '@').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    body = re.sub(r'[ \t]{3,}', '  ', body)
    body = re.sub(r'\n{3,}', '\n\n', body)
    body = body.strip()

    # Try to get Message-ID for proper threading
    message_id = headers.get('message-id', '')
    in_reply_to = headers.get('in-reply-to', '') or message_id

    return {
        'msg_id': msg_id,
        'folder': folder,
        'from': headers.get('from', ''),
        'to': headers.get('to', ''),
        'subject': headers.get('subject', ''),
        'date': headers.get('date', ''),
        'message_id': message_id,
        'in_reply_to': in_reply_to,
        'body': body,
        'body_length': len(body),
    }


def send_reply(msg_id, folder, body_text):
    """himalaya template reply + send 로 답장 발송"""
    try:
        # Step 1: Get reply template from himalaya
        template = run(f'{HIMALAYA} template reply -f "{folder}" {msg_id}')
    except subprocess.CalledProcessError as e:
        return {'success': False, 'error': f'템플릿 생성 실패: {e.stderr}'}

    # Step 2: Replace body in template (blank line 이후 내용 교체)
    lines = template.split('\n')
    output_lines = []
    blank_found = False
    body_inserted = False

    for line in lines:
        output_lines.append(line)
        if not blank_found and line.strip() == '':
            blank_found = True
            output_lines.append(body_text)
            body_inserted = True

    if not body_inserted:
        output_lines.append('')
        output_lines.append(body_text)

    final = '\n'.join(output_lines)

    # Step 3: Send via pipe
    try:
        result = run(
            f'cat <<\'HERMES_EOF\' | {HIMALAYA} template send\n{final}\nHERMES_EOF',
            check=True
        )
        return {'success': True, 'output': result}
    except subprocess.CalledProcessError as e:
        return {'success': False, 'error': f'발송 실패: {e.stderr}', 'template': final[:500]}


def main():
    parser = argparse.ArgumentParser(description='Gmail 답장 유틸리티')
    parser.add_argument('msg_id', help='메시지 ID')
    parser.add_argument('--folder', default='INBOX', help='폴더명')
    parser.add_argument('--read', action='store_true', help='답장 컨텍스트 읽기 모드')
    parser.add_argument('--send', action='store_true', help='답장 발송 모드')
    parser.add_argument('--body', help='답장 본문 (--send 모드)')
    parser.add_argument('--json', action='store_true', help='JSON 출력')
    args = parser.parse_args()

    if args.read:
        result = read_email_for_reply(args.msg_id, args.folder)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f'보낸사람 : {result.get("from", "")}')
            print(f'제목     : {result.get("subject", "")}')
            print(f'날짜     : {result.get("date", "")}')
            print(f'---')
            print(result.get('body', ''))
    elif args.send:
        if not args.body:
            print(json.dumps({'success': False, 'error': '--body 필수'}, ensure_ascii=False))
            sys.exit(1)
        result = send_reply(args.msg_id, args.folder, args.body)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
