# 회의록 자동 작성·발송 에이전트

녹취록을 넣으면 **회의록(.docx)을 자동 작성해 Gmail로 발송**하는 에이전트입니다.

## 무엇을 하나요?
녹취록(txt·pdf) → 회의 내용 요약·구조화 → 표준 양식 회의록 .docx 생성 → Gmail 발송.

## 사전 준비 (최초 1회)
1. Python 3 + 라이브러리: `pip install python-docx`
2. `config/.env` 작성 (`config/.env.example` 참고)
   - Gmail **앱 비밀번호** 필요: Google 계정 → 보안 → 2단계 인증 → 앱 비밀번호(16자리)
   ```
   SMTP_USER=codjs82@gmail.com
   SMTP_APP_PASSWORD=앱비밀번호16자리
   SMTP_FROM_NAME=회의록 자동발송
   ```
3. `config/recipients.json` 에 수신자 설정 (현재: 본인에게만)

## 사용법

### 방법 A. 에이전트에게 맡기기 (권장)
Claude Code에서 이 폴더를 열고 이렇게 요청하세요:
> "`inputs/회의.txt` 녹취록으로 회의록 만들어서 나한테 메일 보내줘"

에이전트가 녹취록을 분석해 회의 JSON을 만들고, 아래 통합 명령을 실행합니다.

### 방법 B. 직접 실행
1) 녹취록을 요약·구조화한 회의 JSON을 만든 뒤(스키마: `scripts/make_minutes.py` 상단),
2) 통합 실행:
```bash
python scripts/run_agent.py \
  --meeting "outputs/2026-07-10/meeting_01.json" \
  --mode test \
  --transcript "부산대 회의 녹취록 예시/01_신입생_수시충원_홍보전략_회의.txt"
```
- `--mode test` : 본인에게 발송 (기본)
- `--mode team` : `recipients.json`의 team 전체에 발송
- `--no-send`   : 발송 없이 파일만 생성

### 개별 스크립트
```bash
python scripts/make_minutes.py <meeting.json> <out.docx>   # 회의록만 생성
python scripts/make_body.py    <meeting.json> <body.txt>   # 본문만 생성
python scripts/send_email.py --mode test --subject "..." \
    --body-file body.txt --attach out.docx                 # 발송만
```

## 산출물 위치
`outputs/<날짜>/` 에 회의록 .docx, `email_body.txt`, `meeting_XX.json`, `발송로그.txt` 가 저장됩니다.

## 팀원에게 확대할 때
`config/recipients.json` 의 `team` 배열에 `{ "name": "...", "email": "..." }` 를 추가하고
`--mode team` 으로 발송하세요.

## 참고
- 회의록 양식은 `skills/ddokham-meeting-minute` 스킬 규격을 따릅니다.
- 이 PC엔 Node.js가 없어 스킬 양식을 python-docx로 동일 구현했습니다.
- 앱 비밀번호 등 민감정보는 `config/.env` 에만 두고 공유하지 마세요.
