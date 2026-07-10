# 3단계 산출물 — SMTP 발송

- **작성일**: 2026-07-10

## 생성 파일
| 경로 | 용도 |
|------|------|
| `scripts/send_email.py` | Gmail SMTP 발송 (test/team/직접지정, 첨부, 로그 기록) |
| `scripts/make_body.py` | 회의 JSON → 이메일 본문(요약·결정·액션) 생성 |
| `outputs/2026-07-10/email_body_01.txt` | 이번 회의 본문 |
| `outputs/2026-07-10/발송로그.txt` | 발송 결과 로그 |

## 설정
- `config/.env`: SMTP_USER=codjs82@gmail.com, 앱 비밀번호 입력 완료
- 발송 방식: smtp.gmail.com:587 (STARTTLS) + 앱 비밀번호
- 앱 비밀번호는 코드/로그에 노출하지 않음(.env 에서만 로드)

## 실행 결과
- **테스트 발송 성공** (2026-07-10 14:56:30 KST)
  - 수신자: codjs82@gmail.com (test_recipient)
  - 제목: [회의록] 2학기 수시모집 신입생 충원 및 홍보 전략 회의 (2026-06-25)
  - 첨부: 회의록 .docx + 본문 요약

## 발송 순서 원칙
1. `--mode test` → 본인(test_recipient) 발송 ✅ 완료
2. 수신 확인
3. `--mode team` → 팀원 전체(recipients.json team) 실발송

## 다음 단계
**4단계 — 흐름 통합**: 녹취록 경로만 주면 (파싱→회의록.docx→본문→발송)이 한 번에 이어지도록 통합 + CLAUDE.md 작성.
