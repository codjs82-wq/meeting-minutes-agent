# -*- coding: utf-8 -*-
"""
회의 JSON → 이메일 본문(텍스트) 생성.
회의록 .docx 는 첨부하고, 본문에는 핵심 요약(안건·결정사항·액션아이템)을 담는다.

사용법:
    python make_body.py <meeting.json> <output_body.txt>
"""
import sys
import json
from pathlib import Path


def build_body(m):
    lines = []
    lines.append(f"안녕하세요. '{m['title']}' 회의록을 공유드립니다.")
    lines.append("")
    lines.append(f"■ 일시: {m.get('datetime', '')}")
    if m.get("location") and m["location"] != "미기재":
        lines.append(f"■ 장소: {m['location']}")
    lines.append(f"■ 참석: {', '.join(m.get('attendees', []))}")
    lines.append("")

    lines.append("■ 결정 사항")
    for dec in m.get("decisions", []):
        lines.append(f"  - {dec}")
    lines.append("")

    lines.append("■ 할 일 (액션 아이템)")
    for ai in m.get("action_items", []):
        owner = ai.get("owner") or "담당자 미정"
        due = ai.get("due") or "기한 미정"
        lines.append(f"  - [{owner}] {ai['task']} (기한: {due})")
    lines.append("")

    lines.append("자세한 내용은 첨부된 회의록 파일을 참고해 주세요.")
    lines.append("감사합니다.")
    return "\n".join(lines)


def main():
    if len(sys.argv) != 3:
        print("사용법: python make_body.py <meeting.json> <output_body.txt>")
        sys.exit(1)
    m = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    Path(sys.argv[2]).write_text(build_body(m), encoding="utf-8")
    print(f"본문 생성 완료: {sys.argv[2]}")


if __name__ == "__main__":
    main()
