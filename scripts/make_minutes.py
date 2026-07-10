# -*- coding: utf-8 -*-
"""
회의록 생성 스크립트 (python-docx)

ddokham-meeting-minute 스킬의 양식(단일 표 6행, 연청색 헤더, ㅇ/- 불릿)을
Python으로 동일하게 구현한다. Node.js 미설치 환경 대응.

사용법:
    python make_minutes.py <meeting.json> <output.docx>

meeting.json 스키마:
{
  "title": "회의명",
  "datetime": "2026. 6. 25.(목) 오후 2:03",
  "location": "미기재",
  "organizer": "정해성",
  "author": "codjs82@gmail.com",
  "attendees": ["정해성", "김유진", ...],
  "report_recipient": "팀원 전체",
  "copies": "",
  "agenda": ["..."],
  "discussion": [ {"topic": "...", "points": ["...", "..."]} ],
  "decisions": ["..."],
  "action_items": [ {"owner":"박성호","task":"...","due":"7월 둘째 주"} ],
  "etc": ["..."]
}
"""
import sys
import json

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "맑은 고딕"
HEADER_FILL = "D6EAF8"  # 연청색


def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def style_run(run, size=11, bold=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    # 한글(동아시아) 폰트 지정
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), FONT)
    rFonts.set(qn("w:ascii"), FONT)
    rFonts.set(qn("w:hAnsi"), FONT)


def add_line(cell, text, size=11, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT,
             first=False):
    """셀에 한 줄(문단) 추가. first=True면 셀의 기본 빈 문단을 재사용."""
    if first and cell.paragraphs and not cell.paragraphs[0].runs:
        p = cell.paragraphs[0]
    else:
        p = cell.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.space_before = Pt(2)
    run = p.add_run(text)
    style_run(run, size=size, bold=bold)
    return p


def set_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def build_body_lines(m):
    """본문(ㅇ 대분류 / - 하위)을 라인 리스트로 구성."""
    lines = []
    lines.append(f"1. 회의명 : {m['title']}")
    lines.append("")

    lines.append("2. 회의 안건")
    for a in m.get("agenda", []):
        lines.append(f"ㅇ {a}")
    lines.append("")

    lines.append("3. 주요 논의 내용")
    for d in m.get("discussion", []):
        lines.append(f"ㅇ {d['topic']}")
        for p in d.get("points", []):
            lines.append(f" - {p}")
    lines.append("")

    lines.append("4. 결정 사항")
    for dec in m.get("decisions", []):
        lines.append(f"ㅇ {dec}")
    lines.append("")

    lines.append("5. 할 일 (액션 아이템)")
    for ai in m.get("action_items", []):
        owner = ai.get("owner") or "담당자 미정"
        due = ai.get("due") or "기한 미정"
        lines.append(f" - [{owner}] {ai['task']} (기한: {due})")
    lines.append("")

    etc = m.get("etc", [])
    if etc:
        lines.append("6. 기타 / 다음 회의")
        for e in etc:
            lines.append(f"ㅇ {e}")

    return lines


def make_document(m):
    doc = Document()
    # 기본 스타일 폰트
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    table = doc.add_table(rows=6, cols=3)
    table.autofit = True
    set_borders(table)

    # ROW 1: 제목 "회 의 록"
    c = table.cell(0, 0).merge(table.cell(0, 2))
    set_cell_shading(c, HEADER_FILL)
    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(c, "회 의 록", size=16, bold=True,
             align=WD_ALIGN_PARAGRAPH.CENTER, first=True)

    # ROW 2: 일시 | 회의장소
    left = table.cell(1, 0).merge(table.cell(1, 1))
    left.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(left, f"일   시 : {m['datetime']}", first=True)
    right = table.cell(1, 2)
    right.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(right, f"회의장소 : {m.get('location', '미기재')}", first=True)

    # ROW 3: 주관 | 작성자
    left = table.cell(2, 0).merge(table.cell(2, 1))
    left.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(left, f"주   관 : {m.get('organizer', '')}", first=True)
    right = table.cell(2, 2)
    right.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(right, f"작 성 자 : {m.get('author', '')}", first=True)

    # ROW 4: 참석자 | 보고대상
    left = table.cell(3, 0).merge(table.cell(3, 1))
    left.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    attendees = m.get("attendees", [])
    add_line(left, f"참 석 자 : ({len(attendees)}명)", first=True)
    for name in attendees:
        add_line(left, f"          - {name}")
    right = table.cell(3, 2)
    right.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    copies = m.get("copies", "")
    rr = f"보고대상 : {m.get('report_recipient', '')}"
    if copies:
        rr += f"    {copies}"
    add_line(right, rr, first=True)

    # ROW 5: 내용 헤더 "내 용"
    c = table.cell(4, 0).merge(table.cell(4, 2))
    set_cell_shading(c, HEADER_FILL)
    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_line(c, "내    용", size=12, bold=True,
             align=WD_ALIGN_PARAGRAPH.CENTER, first=True)

    # ROW 6: 본문
    c = table.cell(5, 0).merge(table.cell(5, 2))
    c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    lines = build_body_lines(m)
    for i, line in enumerate(lines):
        add_line(c, line, first=(i == 0))

    return doc


def main():
    if len(sys.argv) != 3:
        print("사용법: python make_minutes.py <meeting.json> <output.docx>")
        sys.exit(1)
    json_path, out_path = sys.argv[1], sys.argv[2]
    with open(json_path, encoding="utf-8") as f:
        m = json.load(f)
    doc = make_document(m)
    doc.save(out_path)
    print(f"회의록 생성 완료: {out_path}")


if __name__ == "__main__":
    main()
