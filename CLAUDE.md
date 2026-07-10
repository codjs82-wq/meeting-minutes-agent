# 회의록 자동 작성·발송 에이전트

이 에이전트는 **녹취록을 받아 회의록(.docx)을 작성하고 Gmail로 발송**한다.

## 역할
사용자가 녹취록(txt·pdf 등)을 주면 →
① 회의 내용을 요약·구조화하고 → ② 표준 양식 회의록 .docx 를 만들고 →
③ 지정 수신자에게 Gmail로 발송한다.

## 상시 규칙

### 1. 입력
- 녹취록은 `inputs/` 또는 사용자가 지정한 경로에서 읽는다.
- `.txt`는 바로 읽고, `.pdf`는 `pdf` 스킬로 텍스트를 추출한 뒤 처리한다.
- 녹취록 형식: `[제목] [일시] [참석]` 헤더 + `화자 시각 / 발언` 반복.

### 2. 회의록 작성 (핵심)
- 회의 내용을 분석해 아래 구조의 **회의 데이터 JSON**으로 구조화한다.
  (스키마: `scripts/make_minutes.py` 상단 참고)
  - `title, datetime, location, organizer, author, attendees,
     report_recipient, agenda, discussion, decisions, action_items, etc`
- **요약은 상세하게**, **액션 아이템은 `[담당자] 할 일 (기한: …)`** 형식으로.
  담당자·기한이 없으면 `담당자 미정 / 기한 미정`으로 명시.
- 헤더 기본값: 회의장소 없으면 `미기재`, 작성자 기본 `codjs82@gmail.com`,
  주관은 진행자(첫 발화자/안건 제시자)로 추정.
- JSON은 `outputs/<오늘날짜>/meeting_XX.json` 으로 저장한다.
- 회의록 양식은 `skills/ddokham-meeting-minute` 스킬을 따른다
  (단일 표 6행, 연청색 헤더, `ㅇ`/`-` 불릿). 이 환경엔 Node.js가 없어
  스킬 양식을 `scripts/make_minutes.py`(python-docx)로 동일 구현해 둠.

### 3. 발송 (Gmail SMTP)
- 수신자는 `config/recipients.json` 기준.
- **당분간 본인에게만 발송**한다(team = 본인). 실제 팀원 추가 시 team 배열 확장.
- 새 회의를 처음 처리할 땐 `--mode test`(본인)로 먼저 보내고,
  사용자 확인 후 필요 시 `--mode team`.
- SMTP 계정·앱 비밀번호는 `config/.env` 에서만 읽고 화면·로그에 노출 금지.

### 4. 통합 실행 (권장)
회의 데이터 JSON을 만든 뒤, 한 명령으로 [회의록 생성 → 본문 생성 → 발송]:
```
python scripts/run_agent.py --meeting "outputs/<날짜>/meeting_XX.json" \
    --mode test --transcript "<원본 녹취록 경로>"
```
- 생성물: `outputs/<날짜>/<회의명>_회의록.docx`, `email_body.txt`, `발송로그.txt`
- 발송 없이 파일만: `--no-send`

### 5. 작업 원칙
- **한 번에 한 단계씩** 진행하고, 각 단계 완료 후 사용자에게 확인.
- **작업할 때마다 오늘 날짜(YYYY-MM-DD) 폴더**를 만들어 작업 문서를 저장한다.
  회의록 등 산출물은 `outputs/<날짜>/`, 기획·단계 기록은 `<날짜>/`.

## 폴더 구조
```
CLAUDE.md              이 파일(에이전트 지침)
README.md              사용 안내
skills/ddokham-meeting-minute/   회의록 양식 스킬
scripts/
  make_minutes.py      회의 JSON → 회의록 .docx
  make_body.py         회의 JSON → 이메일 본문
  send_email.py        Gmail SMTP 발송
  run_agent.py         통합 실행기(생성→발송)
config/
  recipients.json      수신자(당분간 본인)
  .env                 SMTP 계정·앱 비밀번호(비공개)
  .env.example         .env 템플릿
inputs/                녹취록 원본 보관
outputs/<날짜>/         회의록·본문·JSON·발송로그
```

## 새 회의 처리 절차 (요약)
1. 사용자가 녹취록 제공 → `inputs/`에 두거나 경로 확인
2. 녹취록 분석 → `outputs/<날짜>/meeting_XX.json` 작성 (상세 요약·액션아이템)
3. `python scripts/run_agent.py --meeting … --mode test --transcript …` 실행
4. 본인 메일 수신 확인 → (팀원 확대 시) `--mode team`
