#!/usr/bin/env python3
"""Application tracker (Excel-compatible CSV, UTF-8 with BOM).

Commands:
  status                      create the tracker if missing; print submitted_today, cap, remaining
  dup  --company --title [--url --source --job-id]
                              exit 1 (and print the row) if this job is already tracked, else exit 0
  prior --company NAME        print earlier 'submitted' rows for a company (for "applied before?")
  append --json '{...}'       append one row; unknown keys are rejected; then rebuilds job_tracker.xlsx
  portal --job-url URL [--portal-url URL] [--login TEXT]
                              set where to track an already-logged job: the portal or ATS page (application
                              status, account) and the login ID used there (an email or username, NEVER a
                              password); only these two fields of that row change; then rebuilds job_tracker.xlsx

Accepts dates written as 2026-09-28 or 9/28/2026 (Excel re-saves change the format).
Never reorders existing rows; `portal` changes only the two portal fields of one row.
Older trackers without the portal columns are upgraded in place (columns added, values kept).
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)
from _common import get, load_profile, parse_date, resolve, today  # noqa: E402

COLUMNS = ["date_applied", "company", "job_title", "job_id", "job_url", "source",
           "date_posted", "location", "employment_type", "pay", "base_resume",
           "resume_file", "cover_letter_file", "status", "notes", "portal_url", "portal_login"]
STATUSES = {"submitted", "skipped", "failed"}


def norm(s):
    return " ".join((s or "").split()).casefold()


def tracker_path(profile):
    return resolve(profile, get(profile, "output.tracker", "applications/job_apps.csv"))


def ensure(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerow(COLUMNS)
        return
    with open(path, newline="", encoding="utf-8-sig") as f:
        head = next(csv.reader(f), [])
    if all(c in head for c in COLUMNS):
        return
    with open(path, newline="", encoding="utf-8-sig") as f:   # upgrade: add missing columns, keep every value
        old = list(csv.DictReader(f))
    write_all(path, old)


def write_all(path, rs):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for r in rs:
            w.writerow([r.get(c) or "" for c in COLUMNS])
    os.replace(tmp, path)


def check_no_password(data):
    for k, v in data.items():
        if "pass" in k.casefold() or (k == "portal_login" and v and "pass" in str(v).casefold()):
            sys.exit("refused: never store passwords in the tracker (portal_login is the login ID only)")


def rows(path):
    ensure(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def submitted_on(rs, day):
    return sum(1 for r in rs if parse_date(r.get("date_applied")) == day
               and norm(r.get("status")) == "submitted")


def cmd_status(profile, _):
    path = tracker_path(profile)
    rs = rows(path)
    cap = int(get(profile, "limits.daily_cap", 3))
    n = submitted_on(rs, today(profile))
    print(json.dumps({"tracker": path, "today": str(today(profile)), "rows": len(rs),
                      "submitted_today": n, "cap": cap, "remaining": cap - n}))


def cmd_dup(profile, a):
    for r in rows(tracker_path(profile)):
        hit = None
        if a.url and norm(r.get("job_url")) == norm(a.url):
            hit = "job_url"
        elif a.job_id and a.source and norm(r.get("job_id")) == norm(a.job_id) \
                and norm(r.get("source")).split("/")[0].strip() == norm(a.source).split("/")[0].strip():
            hit = "source+job_id"
        elif norm(r.get("company")) == norm(a.company) and norm(r.get("job_title")) == norm(a.title):
            hit = "company+job_title"
        if hit:
            print(json.dumps({"duplicate": True, "matched_on": hit, "row": r}))
            sys.exit(1)
    print(json.dumps({"duplicate": False}))


def cmd_prior(profile, a):
    hits = [r for r in rows(tracker_path(profile))
            if norm(r.get("company")) == norm(a.company) and norm(r.get("status")) == "submitted"]
    print(json.dumps([{k: r[k] for k in ("date_applied", "job_title", "job_url")} for r in hits]))


def cmd_append(profile, a):
    data = json.loads(a.json)
    unknown = set(data) - set(COLUMNS)
    if unknown:
        sys.exit(f"unknown columns: {sorted(unknown)}")
    check_no_password(data)
    if data.get("status") not in STATUSES:
        sys.exit(f"status must be one of {sorted(STATUSES)}")
    data.setdefault("date_applied", str(today(profile)))
    path = tracker_path(profile)
    ensure(path)
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() > 0:
            f.seek(-1, os.SEEK_END)
            needs_nl = f.read(1) not in (b"\n", b"\r")
        else:
            needs_nl = False
    with open(path, "a", newline="", encoding="utf-8") as f:
        if needs_nl:
            f.write("\r\n")
        csv.writer(f).writerow([data.get(c, "") for c in COLUMNS])
    print(json.dumps({"appended": True, "status": data["status"], "company": data.get("company")}))


def cmd_portal(profile, a):
    path = tracker_path(profile)
    rs = rows(path)
    upd = {k: v for k, v in (("portal_url", a.portal_url), ("portal_login", a.login)) if v is not None}
    if not upd:
        sys.exit("give --portal-url and/or --login")
    check_no_password(upd)
    hits = [r for r in rs if norm(r.get("job_url")) == norm(a.job_url)]
    if len(hits) != 1:
        sys.exit(f"expected exactly one row with job_url {a.job_url!r}, found {len(hits)}")
    hits[0].update(upd)
    write_all(path, rs)
    print(json.dumps({"updated": True, "company": hits[0].get("company"), **upd}))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="job-autopilot.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    d = sub.add_parser("dup")
    d.add_argument("--company", required=True)
    d.add_argument("--title", required=True)
    d.add_argument("--url", default="")
    d.add_argument("--source", default="")
    d.add_argument("--job-id", default="")
    pr = sub.add_parser("prior")
    pr.add_argument("--company", required=True)
    ap = sub.add_parser("append")
    ap.add_argument("--json", required=True)
    po = sub.add_parser("portal")
    po.add_argument("--job-url", required=True)
    po.add_argument("--portal-url")
    po.add_argument("--login")
    a = p.parse_args()
    profile = load_profile(a.profile)
    {"status": cmd_status, "dup": cmd_dup, "prior": cmd_prior, "append": cmd_append,
     "portal": cmd_portal}[a.cmd](profile, a)
    if a.cmd in ("append", "portal"):   # keep the Excel tracker (job_tracker.xlsx) in step
        from excel_tracker import refresh
        refresh(a.profile)


if __name__ == "__main__":
    main()
