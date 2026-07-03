# Hermes Gmail Agent

Gmail 자동 분류, 리치 리포트, AI 답장 초안 작성을 위한 Hermes Agent 스크립트 모음.

## 파일 구성

| 파일 | 용도 |
|------|------|
| `gmail_fetch.py` | 24시간 내 신규 메일 수집 (himalaya IMAP) |
| `gmail_classify.py` | Rule Engine 기반 자동 분류 |
| `gmail_label.py` | Gmail 라벨링/아카이브 헬퍼 |
| `gmail_read_body.py` | 메일 본문 읽기 (HTML 정리, 미리보기) |
| `gmail_reply.py` | 답장 컨텍스트 읽기 + himalaya 발송 |
| `gmail_backlog_classify.py` | 백로그(과거) 메일 일괄 분류 |
| `gmail_bulk_archive.py` | 대량 보관 처리 |
| `gmail_batch_cleanup.py` | 배치 단위 정리 |
| `gmail_fetch_all.py` | 전체 메일 수집 |
| `gmail_morning_report.sh` | 아침 리포트 (레거시) |
| `gmail_tidy.sh` | 정리 스크립트 |

## 설정 파일

Rule Engine 규칙은 `~/.hermes/config/gmail_rules.json` 에서 관리합니다.

## 의존성

- [himalaya](https://github.com/pimalaya/himalaya) CLI (IMAP/SMTP)
- Python 3.8+

## 크론 연동

Hermes Agent의 크론 작업 `c5be8172a0a6` (매일 09:00 KST)에서 실행됩니다.
