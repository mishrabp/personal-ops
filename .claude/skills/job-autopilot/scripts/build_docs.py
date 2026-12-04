#!/usr/bin/env python3
"""Build a tailored resume or cover letter PDF from a JSON spec.

Usage:
  build_docs.py resume spec.json out.pdf
  build_docs.py cover  spec.json out.pdf

Uses only ReportLab's built-in Helvetica fonts (no embedded fonts), so files stay small
and ATS-friendly. Prints pages=N bytes=M. See references/document-spec.md for the schema.
"""
import json
import os
import re
import sys
from xml.sax.saxutils import escape as E

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from reportlab.platypus.flowables import HRFlowable
except ImportError:
    sys.exit("ReportLab is required: run ./claude.sh (installs the pyproject.toml packages into .venv)")

ACCENT = colors.HexColor("#1F3A5F")


def styles(bs):
    return dict(
        name=ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=17, leading=20, alignment=TA_CENTER),
        head=ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10.2, leading=13, alignment=TA_CENTER, textColor=ACCENT),
        contact=ParagraphStyle("c", fontName="Helvetica", fontSize=8.4, leading=10.5, alignment=TA_CENTER),
        sec=ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=10.5, leading=13, spaceBefore=7, spaceAfter=2, textColor=ACCENT),
        body=ParagraphStyle("b", fontName="Helvetica", fontSize=bs, leading=bs * 1.28),
        emp=ParagraphStyle("e", fontName="Helvetica-Bold", fontSize=bs + 0.5, leading=(bs + 0.5) * 1.3, spaceBefore=5),
        role=ParagraphStyle("r", fontName="Helvetica-Bold", fontSize=bs, leading=bs * 1.3, spaceBefore=2),
        blurb=ParagraphStyle("bl", fontName="Helvetica-Oblique", fontSize=bs, leading=bs * 1.28, spaceAfter=1),
        bul=ParagraphStyle("bu", fontName="Helvetica", fontSize=bs, leading=bs * 1.28, leftIndent=11, bulletIndent=2),
        letter=ParagraphStyle("l", fontName="Helvetica", fontSize=10.3, leading=14, spaceAfter=8),
    )


def build_resume(d, out):
    bs = max(9.0, min(10.5, float(d.get("body_size", 9.3))))
    st = styles(bs)
    m = 0.55 * inch
    doc = SimpleDocTemplate(out, pagesize=letter, leftMargin=m, rightMargin=m, topMargin=m, bottomMargin=m,
                            title=d.get("title", ""), author=d.get("name", "").title())
    s = [Paragraph(E(d["name"]), st["name"]), Paragraph(E(d["headline"]), st["head"]),
         Paragraph(E(d["contact"]), st["contact"])]

    def sec(t):
        s.append(Paragraph(E(t.upper()), st["sec"]))
        s.append(HRFlowable(width="100%", thickness=0.7, color=ACCENT, spaceBefore=1, spaceAfter=3))

    def summary():
        sec("Executive Summary")
        s.append(Paragraph(E(d["summary"]), st["body"]))

    def competencies():
        sec("Core Competencies")
        for k, v in d["competencies"]:
            s.append(Paragraph("<b>%s:</b> %s" % (E(k), E(v)), st["body"]))

    def experience():
        sec("Professional Experience")
        for emp in d["experience"]:
            s.append(Paragraph("%s — %s" % (E(emp["employer"]), E(emp.get("location", ""))), st["emp"]))
            for r in emp["roles"]:
                s.append(Paragraph("%s | %s" % (E(r["title"]), E(r["dates"])), st["role"]))
                if r.get("blurb"):
                    s.append(Paragraph(E(r["blurb"]), st["blurb"]))
                for b in r.get("bullets", []):
                    s.append(Paragraph(E(b), st["bul"], bulletText="•"))

    def education():
        sec("Education")
        for e in d["education"]:
            s.append(Paragraph(E(e), st["bul"], bulletText="•"))

    def certs():
        if d.get("certs"):
            sec("Certifications")
            s.append(Paragraph(E(d["certs"]), st["body"]))

    parts = dict(summary=summary, competencies=competencies, experience=experience,
                 education=education, certs=certs)
    for name in d.get("sections_order", ["summary", "competencies", "experience", "education", "certs"]):
        parts[name]()
    doc.build(s)


def build_cover(d, out):
    st = styles(9.3)
    doc = SimpleDocTemplate(out, pagesize=letter, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=0.8 * inch, bottomMargin=0.8 * inch,
                            title=d.get("title", ""), author=d.get("name", ""))
    s = [Paragraph(E(d["name"]), ParagraphStyle("x", fontName="Helvetica-Bold", fontSize=15, leading=18)),
         Paragraph(E(d["contact"]), ParagraphStyle("y", fontName="Helvetica", fontSize=9, leading=12, spaceAfter=14)),
         Paragraph(E(d["date"]), st["letter"])]
    for line in d.get("to", []):
        s.append(Paragraph(E(line), ParagraphStyle("t", parent=st["letter"], spaceAfter=0)))
    s.append(Spacer(1, 10))
    s.append(Paragraph("<b>Re: %s</b>" % E(d["re"]), st["letter"]))
    s.append(Paragraph(E(d["salutation"]), st["letter"]))
    for p in d["paras"]:
        s.append(Paragraph(E(p), st["letter"]))
    s.append(Paragraph("%s<br/>%s" % (E(d.get("closing", "Sincerely,")), E(d["name"])), st["letter"]))
    doc.build(s)


def page_count(path):
    with open(path, "rb") as f:
        m = re.findall(rb"/Count (\d+)", f.read())
    return max(int(x) for x in m) if m else 0


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("resume", "cover"):
        sys.exit(__doc__)
    kind, spec, out = sys.argv[1:]
    with open(spec, encoding="utf-8") as f:
        d = json.load(f)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    (build_resume if kind == "resume" else build_cover)(d, out)
    print(f"pages={page_count(out)} bytes={os.path.getsize(out)} file={out}")


if __name__ == "__main__":
    main()
