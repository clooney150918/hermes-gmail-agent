#!/usr/bin/env python3
"""Gmail Rule Engine — 1차 분류 + 본문 미리보기

파이프라인:
  1. gmail_rules.json 로드 → 발신자·키워드 기반 결정적 분류
  2. 미분류 메일은 himalaya로 본문 미리보기(500자) 첨부
  3. JSON 결과 출력 → cron의 LLM이 나머지 처리

입력: stdin — gmail_fetch.py 출력 JSON ({"total": N, "emails": [...]})
출력: stdout — 분류 결과 JSON
  {
    "auto": [{"id": X, "category": "업무", "rule": "rule_index"}],
    "llm_required": [{"id": X, "from": "...", "subject": "...", "body_preview": "...", "from_addr": "..."}],
    "stats": {"total": N, "auto": N, "llm_required": N}
  }
"""
import json, sys, os, subprocess, re
from pathlib import Path

RULES_PATH = os.path.expanduser("~/.hermes/config/gmail_rules.json")


def load_rules():
    with open(RULES_PATH) as f:
        config = json.load(f)
    return config["rules"], config.get("default_category", "보관")


def match_rule(email, rule):
    """rule 매칭: 모든 조건이 AND로 충족되어야 함."""
    from_addr = email.get("from_addr", "")
    from_name = email.get("from", "")
    subject = email.get("subject", "")

    # from_addr 정확 매칭
    if "from_addr" in rule:
        if from_addr != rule["from_addr"]:
            return False

    # from_addr 부분 매칭
    if "from_addr_contains" in rule:
        if rule["from_addr_contains"] not in from_addr:
            return False

    # 발신자 이름 정확 매칭
    if "from" in rule:
        if rule["from"] not in from_name:
            return False

    # 제목 키워드 매칭 (하나라도 포함하면 매칭)
    if "subject_contains" in rule:
        keywords = rule["subject_contains"]
        if isinstance(keywords, str):
            keywords = [keywords]
        if not any(k.lower() in subject.lower() for k in keywords):
            return False

    return True


def classify(email, rules):
    """단일 메일 분류 → (category, rule_index) or (None, None)"""
    for i, rule in enumerate(rules):
        if match_rule(email, rule):
            return rule["category"], i
    return None, None


def fetch_body_preview(msg_id, max_chars=500):
    """himalaya로 메일 본문 첫 max_chars자 추출"""
    try:
        cmd = f"himalaya message read {msg_id}"
        raw = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL, timeout=15)
        # 헤더 제거: 첫 빈 줄 이후가 본문
        parts = raw.split("\n\n", 1)
        body = parts[1] if len(parts) > 1 else raw
        # quoted-printable 정리, 연속 공백 압축
        body = re.sub(r'\s+', ' ', body).strip()
        return body[:max_chars]
    except Exception:
        return ""


def main():
    # 입력 읽기
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, KeyError):
        data = {"emails": []}

    emails = data.get("emails", [])
    rules, default_cat = load_rules()

    auto = []
    llm_required = []

    for email in emails:
        cat, rule_idx = classify(email, rules)
        if cat is not None:
            auto.append({
                "id": email["id"],
                "category": cat,
                "rule": rule_idx,
                "subject": email.get("subject", ""),
                "from": email.get("from", ""),
            })
        else:
            # 본문 미리보기 추가
            body = fetch_body_preview(email["id"])
            llm_required.append({
                "id": email["id"],
                "from": email.get("from", ""),
                "from_addr": email.get("from_addr", ""),
                "subject": email.get("subject", ""),
                "date": email.get("date", ""),
                "has_attachment": email.get("has_attachment", False),
                "body_preview": body,
            })

    result = {
        "auto": auto,
        "llm_required": llm_required,
        "stats": {
            "total": len(emails),
            "auto": len(auto),
            "llm_required": len(llm_required),
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
