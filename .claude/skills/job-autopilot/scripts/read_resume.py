#!/usr/bin/env python3
"""Print a source resume as plain text: .pdf (pdftotext -layout), .docx (python-docx), .md/.txt (as is).

Usage: read_resume.py FILE [FILE ...]
       read_resume.py --profile job-autopilot.yaml     # every base resume the profile resolves to, with its use_for
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401


def read(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("pdftotext not found: run ./claude.sh (installs poppler-utils), or read the PDF with the Read tool")
        return subprocess.run(["pdftotext", "-layout", path, "-"], check=True, capture_output=True, text=True).stdout
    if ext == ".docx":
        try:
            import docx
        except ImportError:
            sys.exit("python-docx is required: run ./claude.sh")
        d = docx.Document(path)
        lines = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                lines.append(" | ".join(c.text.strip() for c in row.cells))
        return "\n".join(lines)
    if ext in (".md", ".txt"):
        with open(path, encoding="utf-8") as f:
            return f.read()
    sys.exit(f"unsupported resume type {ext!r}: use .pdf, .docx, .md or .txt")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--profile":
        if len(sys.argv) != 3:
            sys.exit(__doc__)
        from _common import load_profile, resumes
        items = [(r["file"], r["use_for"]) for r in resumes(load_profile(sys.argv[2]))]
        if not items:
            sys.exit("no base resumes found (contexts/resumes, or resumes: in the profile)")
    else:
        items = [(p, None) for p in sys.argv[1:]]
    for p, use_for in items:
        if not os.path.isfile(p):
            sys.exit(f"not found: {p}")
        print(f"===== {os.path.basename(p)}" + (f"   [use for: {use_for}]" if use_for else ""))
        print(read(p))


if __name__ == "__main__":
    main()
