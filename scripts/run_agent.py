# -*- coding: utf-8 -*-
"""
회의록 자동 작성·발송 통합 실행기

하나의 명령으로 [회의록 .docx 생성 → 이메일 본문 생성 → Gmail 발송]을 잇는다.
녹취록 → 회의 데이터(meeting.json) 변환(지능적 요약)은 에이전트(Claude)가
수행하여 meeting.json 으로 저장한 뒤, 이 스크립트가 나머지를 자동 처리한다.

사용법:
    python run_agent.py --meeting <meeting.json> [--mode test|team] [--no-send]
                        [--transcript <원본 녹취록>]

동작:
    1) outputs/<오늘날짜>/ 에 회의록 .docx 와 email_body.txt 생성
    2) (원본 녹취록 지정 시) inputs/ 로 복사 보관
    3) --no-send 가 아니면 send_email.py 로 Gmail 발송 (기본 mode=test=본인)
"""
import sys
import json
import shutil
import argparse
import subprocess
from pathlib import Path
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = Path(__file__).resolve().parent
BASE = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from make_minutes import make_document          # noqa: E402
from make_body import build_body                 # noqa: E402

KST = timezone(timedelta(hours=9))


def safe_filename(name):
    for ch in '\\/:*?"<>|':
        name = name.replace(ch, "_")
    return name.replace(" ", "_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meeting", required=True, help="회의 데이터 JSON 경로")
    ap.add_argument("--mode", choices=["test", "team"], default="test",
                    help="test=본인, team=팀원 전체 (기본 test)")
    ap.add_argument("--no-send", action="store_true", help="발송하지 않고 파일만 생성")
    ap.add_argument("--transcript", help="원본 녹취록 경로(있으면 inputs/로 보관)")
    args = ap.parse_args()

    m = json.loads(Path(args.meeting).read_text(encoding="utf-8"))
    today = datetime.now(KST).strftime("%Y-%m-%d")
    out_dir = BASE / "outputs" / today
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) 회의록 .docx
    docx_name = safe_filename(m["title"]) + "_회의록.docx"
    docx_path = out_dir / docx_name
    doc = make_document(m)
    doc.save(str(docx_path))
    print(f"[1/3] 회의록 생성: {docx_path}")

    # 2) 이메일 본문
    body_path = out_dir / "email_body.txt"
    body_path.write_text(build_body(m), encoding="utf-8")
    print(f"[2/3] 본문 생성: {body_path}")

    # 원본 녹취록 보관
    if args.transcript:
        src = Path(args.transcript)
        if src.exists():
            inputs_dir = BASE / "inputs"
            inputs_dir.mkdir(exist_ok=True)
            shutil.copy2(src, inputs_dir / src.name)
            print(f"      원본 녹취록 보관: inputs/{src.name}")

    if args.no_send:
        print("[3/3] --no-send 지정: 발송 생략")
        return

    # 3) Gmail 발송
    subject = f"[회의록] {m['title']} ({m.get('datetime', '')})"
    cmd = [sys.executable, str(SCRIPT_DIR / "send_email.py"),
           "--mode", args.mode,
           "--subject", subject,
           "--body-file", str(body_path),
           "--attach", str(docx_path)]
    print(f"[3/3] 이메일 발송 (mode={args.mode}) ...")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("[오류] 이메일 발송 실패 (위 로그 참고)")
    print("완료: 회의록 작성 → 발송까지 통합 실행 성공")


if __name__ == "__main__":
    main()
