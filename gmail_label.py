#!/usr/bin/env python3
"""Gmail 라벨링 + 아카이브 헬퍼 — himalaya CLI 기반"""
import subprocess, sys, json

def run(cmd):
    """Run shell command, return stdout"""
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)

def shlex_quote(s):
    """Simple shell quoting for Python"""
    return "'" + s.replace("'", "'\\''") + "'"

def apply_label(msg_id, label):
    """Apply a Gmail label — himalaya message copy <FOLDER> <ID>"""
    cmd = f"himalaya message copy {shlex_quote(label)} {msg_id}"
    run(cmd)
    return True

def archive(msg_id):
    """Archive + label: move directly to 보관 folder (applies label AND removes from inbox)"""
    cmd = f"himalaya message move '보관' {msg_id}"
    run(cmd)
    return True

def mark_read(msg_id):
    """Mark as read — himalaya flag add <ID> <FLAG>"""
    cmd = f"himalaya flag add {msg_id} seen"
    run(cmd)
    return True

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(json.dumps({'error': 'Usage: gmail_label.py <action> <msg_id> [label]'}))
        sys.exit(1)

    action = sys.argv[1]
    msg_id = sys.argv[2]
    label = sys.argv[3] if len(sys.argv) > 3 else None

    result = {'action': action, 'msg_id': msg_id}

    try:
        if action == 'label' and label:
            result['label'] = label
            result['success'] = apply_label(msg_id, label)
        elif action == 'archive':
            mark_read(msg_id)
            result['success'] = archive(msg_id)
        elif action == 'read':
            result['success'] = mark_read(msg_id)
        else:
            result['error'] = f'Unknown action: {action}'
    except Exception as e:
        result['error'] = str(e)
        result['success'] = False

    print(json.dumps(result, ensure_ascii=False))
