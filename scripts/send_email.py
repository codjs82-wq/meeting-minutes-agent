# -*- coding: utf-8 -*-
"""
회의록 이메일 발송 스크립트 (Gmail SMTP)

config/.env 에서 계정 정보를 읽어 회의록(.docx)을 첨부해 발송한다.
발송 결과는 outputs/<날짜>/발송로그.txt 에 기록한다.

사용법:
    # 테스트(본인) 발송
    python send_email.py --mode test  --attach "<회의록.docx>" --subject "제목" --body-file "<본문.txt>"
    # 팀원 전체 실발송
    python send_email.py --mode team  --attach "<회의록.docx>" --subject "제목" --body-file "<본문.txt>"
    # 임의 수신자 지정
    python send_email.py --to a@b.com,c@d.com --attach ... --subject ... --body "본문 텍스트"
"""
import os
import sys
import json
import argparse
import smtplib
import mimetypes
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent          # 프로젝트 루트
ENV_PATH = BASE / "config" / ".env"
RECIPIENTS_PATH = BASE / "config" / "recipients.json"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
KST = timezone(timedelta(hours=9))


def load_env(path=ENV_PATH):
    env = {}
    if not path.exists():
        raise SystemExit(f"[오류] .env 파일이 없습니다: {path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    return env


def load_recipients(mode, to_arg):
    if to_arg:
        return [e.strip() for e in to_arg.split(",") if e.strip()]
    data = json.loads(RECIPIENTS_PATH.read_text(encoding="utf-8"))
    if mode == "test":
        return [data["test_recipient"]["email"]]
    if mode == "team":
        return [m["email"] for m in data.get("team", []) if m.get("email")]
    raise SystemExit("[오류] 수신자를 결정할 수 없습니다. --mode test|team 또는 --to 를 지정하세요.")


def build_message(env, recipients, subject, body, attach_path):
    msg = EmailMessage()
    from_name = env.get("SMTP_FROM_NAME", "회의록 자동발송")
    msg["From"] = f"{from_name} <{env['SMTP_USER']}>"
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    if attach_path:
        p = Path(attach_path)
        if not p.exists():
            raise SystemExit(f"[오류] 첨부파일이 없습니다: {p}")
        ctype, _ = mimetypes.guess_type(str(p))
        if ctype is None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        msg.add_attachment(p.read_bytes(), maintype=maintype,
                           subtype=subtype, filename=p.name)
    return msg


def log_result(attach_path, recipients, subject, ok, detail):
    # 로그는 첨부(회의록)가 있는 outputs/<날짜>/ 폴더에 남긴다
    if attach_path:
        log_dir = Path(attach_path).resolve().parent
    else:
        log_dir = BASE / "outputs" / datetime.now(KST).strftime("%Y-%m-%d")
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")
    line = (f"[{stamp}] {'성공' if ok else '실패'} | 수신자: {', '.join(recipients)} "
            f"| 제목: {subject} | {detail}\n")
    with open(log_dir / "발송로그.txt", "a", encoding="utf-8") as f:
        f.write(line)
    return log_dir / "발송로그.txt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["test", "team"], help="test=본인, team=팀원 전체")
    ap.add_argument("--to", help="쉼표구분 수신자(직접 지정 시)")
    ap.add_argument("--subject", required=True)
    ap.add_argument("--body", help="본문 텍스트")
    ap.add_argument("--body-file", help="본문 텍스트 파일 경로")
    ap.add_argument("--attach", help="첨부할 회의록(.docx) 경로")
    args = ap.parse_args()

    env = load_env()
    if not env.get("SMTP_USER") or not env.get("SMTP_APP_PASSWORD"):
        raise SystemExit("[오류] .env 에 SMTP_USER / SMTP_APP_PASSWORD 를 설정하세요.")
    if "REPLACE" in env["SMTP_APP_PASSWORD"]:
        raise SystemExit("[오류] .env 의 SMTP_APP_PASSWORD 가 자리표시자입니다. 앱 비밀번호를 입력하세요.")

    # 앱 비밀번호 공백 제거(구글이 4자리씩 공백 표기하는 경우 대비)
    env["SMTP_APP_PASSWORD"] = env["SMTP_APP_PASSWORD"].replace(" ", "")

    recipients = load_recipients(args.mode, args.to)
    if not recipients:
        raise SystemExit("[오류] 수신자가 비어 있습니다. recipients.json 을 확인하세요.")

    body = args.body or ""
    if args.body_file:
        body = Path(args.body_file).read_text(encoding="utf-8")

    msg = build_message(env, recipients, args.subject, body, args.attach)

    print(f"발송 시도 → {recipients}")
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as s:
            s.starttls()
            s.login(env["SMTP_USER"], env["SMTP_APP_PASSWORD"])
            s.send_message(msg)
        path = log_result(args.attach, recipients, args.subject, True, "발송 완료")
        print(f"[성공] 발송 완료. 로그: {path}")
    except Exception as e:
        log_result(args.attach, recipients, args.subject, False, f"{type(e).__name__}: {e}")
        print(f"[실패] {type(e).__name__}: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
