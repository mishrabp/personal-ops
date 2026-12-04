#!/usr/bin/env python3
"""Excel tracker of every job: outputs/job-autopilot/job_tracker.xlsx, rebuilt from the CSV tracker and the shortlist.

Usage: excel_tracker.py --profile outputs/job-autopilot/job-autopilot.yaml [build]

Sheets:
  Applications  every tracker row (submitted / skipped / failed), newest first, with links to the posting and to the
                tailored resume and cover letter, the portal to track it on and the login ID used there
                (never a password), plus YOUR columns: Response, Follow-up date, My notes.
  Shortlist     jobs found and waiting for approval.
  Summary       live counts (Excel formulas) by status, response, base resume and source, and per day.

The CSV (applications/job_apps.csv) stays the source of truth: the scripts append to it and this workbook is
regenerated after every change (tracker.py append, shortlist.py add/done call it automatically). What you type in
Response / Follow-up date / My notes is read back from the existing workbook and kept, matched by job URL (or
company + title + date). Edit only those three columns; anything else you change in the workbook is overwritten.
If the workbook is open in Excel (locked), the rebuild is skipped with a warning and happens on the next change.
"""
import argparse
import csv
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)
from _common import get, load_profile, parse_date, resolve  # noqa: E402

USER_COLS = ["Response", "Follow-up date", "My notes"]
RESPONSES = ["", "No response", "Recruiter screen", "Interview", "Final round", "Offer", "Rejected", "Withdrawn"]
APP_COLS = [  # (header, csv key or None, width)
    ("Date applied", "date_applied", 12), ("Status", "status", 11), ("Company", "company", 22),
    ("Job title", "job_title", 34), ("Location", "location", 20), ("Pay", "pay", 16),
    ("Type", "employment_type", 12), ("Source", "source", 14), ("Posted", "date_posted", 11),
    ("Base resume", "base_resume", 30), ("Posting", "job_url", 10),
    ("Portal", "portal_url", 10), ("Portal login", "portal_login", 26), ("Resume", "resume_file", 10),
    ("Cover letter", "cover_letter_file", 12), ("Notes", "notes", 40), ("Job ID", "job_id", 14),
]


def paths(profile):
    base = profile["_base_dir"]
    xlsx = resolve(profile, get(profile, "output.excel", "job_tracker.xlsx"))
    csv_path = resolve(profile, get(profile, "output.tracker", "applications/job_apps.csv"))
    apps_dir = resolve(profile, get(profile, "output.applications_dir", "applications"))
    return base, xlsx, csv_path, apps_dir


def key(r):
    url = " ".join((r.get("job_url") or "").split()).casefold()
    if url:
        return "u:" + url
    return "c:" + "|".join(" ".join((r.get(k) or "").split()).casefold() for k in ("company", "job_title", "date_applied"))


def read_user_cols(xlsx):
    """{row key: {Response, Follow-up date, My notes}} from the current workbook, if any"""
    if not os.path.exists(xlsx):
        return {}
    from openpyxl import load_workbook
    try:
        ws = load_workbook(xlsx)["Applications"]
    except Exception:
        return {}
    head = [c.value for c in ws[1]]
    idx = {h: i for i, h in enumerate(head)}
    if not all(h in idx for h in USER_COLS + ["_key"]):
        return {}
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        k = row[idx["_key"]]
        if k:
            vals = {h: row[idx[h]] for h in USER_COLS}
            if any(v not in (None, "") for v in vals.values()):
                out[k] = vals
    return out


def as_date(s):
    d = parse_date(s)
    return d if d else (s or "")


def build(profile):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.table import Table, TableStyleInfo

    base, xlsx, csv_path, apps_dir = paths(profile)
    rows = []
    if os.path.exists(csv_path):
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (parse_date(r.get("date_applied")) or datetime.date.min), reverse=True)
    keep = read_user_cols(xlsx)
    sl_path = os.path.join(apps_dir, "shortlist.json")
    shortlist = json.load(open(sl_path, encoding="utf-8"))["jobs"] if os.path.exists(sl_path) else []

    wb = Workbook()
    bold = Font(bold=True, color="FFFFFF"); head_fill = PatternFill("solid", fgColor="1F3A5F")
    link = Font(color="0563C1", underline="single")

    # ---------------------------------------------------------------- Applications
    ws = wb.active; ws.title = "Applications"
    headers = [h for h, _, _ in APP_COLS] + USER_COLS + ["_key"]
    ws.append(headers)
    for r in rows:
        k = key(r); mine = keep.get(k, {})
        vals = []
        for h, col, _ in APP_COLS:
            v = r.get(col, "")
            vals.append(as_date(v) if col in ("date_applied", "date_posted") else v)
        vals += [mine.get("Response") or "", mine.get("Follow-up date") or "", mine.get("My notes") or "", k]
        ws.append(vals)
        n = ws.max_row
        for i, (h, col, _) in enumerate(APP_COLS, 1):
            c = ws.cell(n, i); v = r.get(col, "")
            if col in ("job_url", "portal_url") and v:
                c.value = "open"; c.hyperlink = v; c.font = link
            elif col in ("resume_file", "cover_letter_file") and v:
                p = v if os.path.isabs(v) else os.path.join(base, v)
                if not os.path.exists(p):
                    p = os.path.join(apps_dir, os.path.basename(v))
                c.value = "PDF" if os.path.exists(p) else os.path.basename(v)
                if os.path.exists(p):
                    c.hyperlink = os.path.relpath(p, os.path.dirname(xlsx)).replace(os.sep, "/"); c.font = link
            elif col in ("date_applied", "date_posted") and isinstance(c.value, datetime.date):
                c.number_format = "yyyy-mm-dd"
        fu = ws.cell(n, len(APP_COLS) + 2)
        if isinstance(fu.value, (datetime.date, datetime.datetime)):
            fu.number_format = "yyyy-mm-dd"
    last = max(ws.max_row, 2)
    widths = [w for _, _, w in APP_COLS] + [16, 14, 40, 4]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions[get_column_letter(len(headers))].hidden = True   # _key: matches your notes across rebuilds
    for c in ws[1]:
        c.font = bold; c.fill = head_fill; c.alignment = Alignment(vertical="center")
    for c in ws[1][len(APP_COLS):len(APP_COLS) + 3]:
        c.fill = PatternFill("solid", fgColor="2E7D32")   # green header = your columns
    ws.freeze_panes = "D2"
    if rows:
        ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"
        t = Table(displayName="Applications", ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
        ws.add_table(t)
    else:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"
    resp_col = get_column_letter(len(APP_COLS) + 1)
    dv = DataValidation(type="list", formula1='"' + ",".join(x for x in RESPONSES if x) + '"', allow_blank=True)
    ws.add_data_validation(dv); dv.add(f"{resp_col}2:{resp_col}{max(last, 500)}")
    fu_col = get_column_letter(len(APP_COLS) + 2)
    dv2 = DataValidation(type="date", operator="greaterThan", formula1="DATE(2020,1,1)", allow_blank=True)
    ws.add_data_validation(dv2); dv2.add(f"{fu_col}2:{fu_col}{max(last, 500)}")
    status_rng = f"B2:B{max(last, 500)}"
    for word, color in (("submitted", "C8E6C9"), ("skipped", "FFF3CD"), ("failed", "F8D7DA")):
        ws.conditional_formatting.add(status_rng, CellIsRule(operator="equal", formula=[f'"{word}"'],
                                                             fill=PatternFill("solid", fgColor=color)))
    for word, color in (("Offer", "A5D6A7"), ("Interview", "BBDEFB"), ("Final round", "90CAF9"), ("Rejected", "EEEEEE")):
        ws.conditional_formatting.add(f"{resp_col}2:{resp_col}{max(last, 500)}",
                                      CellIsRule(operator="equal", formula=[f'"{word}"'],
                                                 fill=PatternFill("solid", fgColor=color)))

    # ---------------------------------------------------------------- Shortlist
    ss = wb.create_sheet("Shortlist")
    sh = ["#", "Group", "Company", "Job title", "Location", "Pay", "Base resume", "Fit", "Apply via", "Source",
          "Posted", "Added", "Posting", "Note"]
    ss.append(sh)
    for j in sorted(shortlist, key=lambda x: (x.get("priority_group") or 99, x["id"])):
        ss.append([j["id"], j.get("priority_group", ""), j.get("company", ""), j.get("job_title", ""),
                   j.get("location", ""), j.get("pay", ""), j.get("base_resume", ""), j.get("fit", ""),
                   j.get("apply_route", ""), j.get("source", ""), j.get("date_posted", ""), j.get("added", ""),
                   "open", j.get("blockers", "")])
        c = ss.cell(ss.max_row, 13); c.hyperlink = j.get("job_url", ""); c.font = link
    for i, w in enumerate([5, 7, 22, 34, 20, 16, 28, 40, 22, 14, 11, 11, 9, 30], 1):
        ss.column_dimensions[get_column_letter(i)].width = w
    for c in ss[1]:
        c.font = bold; c.fill = head_fill
    ss.freeze_panes = "C2"
    ss.cell(ss.max_row + 2, 1, "Approve jobs by ticking them in applications/Shortlist.md, then run /job-autopilot apply.").font = Font(italic=True, color="666666")

    # ---------------------------------------------------------------- Summary (live formulas)
    sm = wb.create_sheet("Summary", 0)
    sm["A1"] = "Job search tracker"; sm["A1"].font = Font(bold=True, size=16, color="1F3A5F")
    sm["A2"] = f"Rebuilt {datetime.datetime.now():%Y-%m-%d %H:%M} from {os.path.relpath(csv_path, os.path.dirname(xlsx))}. Counts update as you edit Response."
    sm["A2"].font = Font(italic=True, color="666666")
    A = "Applications!"
    r = 4

    def block(title, items, col_letter, extra=None):
        nonlocal r
        sm.cell(r, 1, title).font = Font(bold=True, color="1F3A5F"); r += 1
        for it in items:
            sm.cell(r, 1, it)
            sm.cell(r, 2, f'=COUNTIF({A}{col_letter}:{col_letter},A{r})')
            r += 1
        r += 1

    sm.cell(r, 1, "Totals").font = Font(bold=True, color="1F3A5F"); r += 1
    sm.cell(r, 1, "Jobs attempted"); sm.cell(r, 2, f'=COUNTA({A}A:A)-1'); r += 1
    sm.cell(r, 1, "Submitted"); sm.cell(r, 2, f'=COUNTIF({A}B:B,"submitted")'); r += 1
    sm.cell(r, 1, "Submitted, last 7 days"); sm.cell(r, 2, f'=COUNTIFS({A}B:B,"submitted",{A}A:A,">="&(TODAY()-6))'); r += 1
    sm.cell(r, 1, "Waiting for approval (shortlist)"); sm.cell(r, 2, len(shortlist)); r += 1
    sm.cell(r, 1, "Response rate (any reply / submitted)")
    sm.cell(r, 2, f'=IFERROR((COUNTA({A}{resp_col}:{resp_col})-1-COUNTIF({A}{resp_col}:{resp_col},"No response"))/COUNTIF({A}B:B,"submitted"),0)')
    sm.cell(r, 2).number_format = "0%"; r += 2
    block("By status", ["submitted", "skipped", "failed"], "B")
    block("By response", [x for x in RESPONSES if x], resp_col)
    resumes = sorted({(x.get("base_resume") or "").split(":")[0].strip() for x in rows if x.get("base_resume")})
    if resumes:
        sm.cell(r, 1, "By base resume (submitted)").font = Font(bold=True, color="1F3A5F"); r += 1
        for name in resumes:
            sm.cell(r, 1, name); sm.cell(r, 2, f'=COUNTIFS({A}J:J,A{r}&"*",{A}B:B,"submitted")'); r += 1
        r += 1
    sources = sorted({x.get("source") for x in rows if x.get("source")})
    if sources:
        block("By source", sources, "H")
    days = sorted({parse_date(x.get("date_applied")) for x in rows if parse_date(x.get("date_applied"))}, reverse=True)[:14]
    if days:
        sm.cell(r, 1, "Submitted per day (last 14 active days)").font = Font(bold=True, color="1F3A5F"); r += 1
        for d in days:
            sm.cell(r, 1, d).number_format = "yyyy-mm-dd"
            sm.cell(r, 2, f'=COUNTIFS({A}A:A,A{r},{A}B:B,"submitted")'); r += 1
    sm.column_dimensions["A"].width = 42; sm.column_dimensions["B"].width = 12

    # ---------------------------------------------------------------- save (atomic; skip if Excel holds it open)
    tmp = xlsx + ".part"
    wb.save(tmp)
    try:
        os.replace(tmp, xlsx)
    except PermissionError:
        os.remove(tmp)
        print(json.dumps({"excel": xlsx, "updated": False,
                          "warning": "workbook is open in Excel; close it and it will update on the next change"}))
        return False
    print(json.dumps({"excel": xlsx, "updated": True, "applications": len(rows), "shortlist": len(shortlist),
                      "kept_user_entries": len(keep)}))
    return True


def refresh(profile_path):
    """best-effort rebuild for other scripts: never fails the caller"""
    try:
        build(load_profile(profile_path))
    except ImportError:
        print('{"excel": "skipped: openpyxl missing, run ./claude.sh"}', file=sys.stderr)
    except Exception as e:  # pragma: no cover
        print(json.dumps({"excel": f"skipped: {e}"}), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", default="outputs/job-autopilot/job-autopilot.yaml")
    ap.add_argument("cmd", nargs="?", default="build", choices=["build"])
    a = ap.parse_args()
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        sys.exit("openpyxl is required: run ./claude.sh (installs the pyproject.toml packages into .venv)")
    build(load_profile(a.profile))


if __name__ == "__main__":
    main()
