#!/usr/bin/env python3
"""Shortlist of matching jobs awaiting the user's approval (applications/shortlist.json + Shortlist.md checkboxes).

The search phase adds jobs here instead of applying; the user ticks the ones to apply to in Shortlist.md
(`- [x]`) or names them by number, and marks the ones he never wants with `- [-]`; the apply phase applies to the
ticked ones and logs the rejected ones as skipped so they never come back. Unmarked jobs stay pending.

Commands (all take --profile job-autopilot.yaml):
  add --json '{...}'      add a job (company, job_title, job_url required); prints its number. Exit 1 if already listed
  has --url URL           exit 1 if the URL is already on the shortlist (use with tracker.py dup when searching)
  render                  rewrite Shortlist.md from shortlist.json, keeping existing ticks
  selected [--ids 1,3]    print the ticked jobs (or the given numbers) as JSON, best first
  rejected                print the jobs marked [-] as JSON
  done --id N             remove job N from the shortlist (after it was submitted/skipped/failed and logged)
  list                    print every pending job as JSON
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)
from _common import get, load_profile, resolve, today  # noqa: E402

FIELDS = ["company", "job_title", "job_url", "source", "job_id", "date_posted", "location", "employment_type",
          "pay", "priority_group", "base_resume", "fit", "apply_route", "blockers"]
LINE = re.compile(r"^- \[( |x|X|-)\] \*\*#(\d+)\*\*")


def paths(profile):
    d = resolve(profile, get(profile, "output.applications_dir", "applications"))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "shortlist.json"), os.path.join(d, "Shortlist.md")


def load(profile):
    j, _ = paths(profile)
    if not os.path.exists(j):
        return {"next_id": 1, "jobs": []}
    with open(j, encoding="utf-8") as f:
        return json.load(f)


def ticks(profile):
    _, md = paths(profile)
    out = {}
    if os.path.exists(md):
        with open(md, encoding="utf-8") as f:
            for line in f:
                m = LINE.match(line)
                if m:
                    out[int(m.group(2))] = m.group(1).lower()   # "x" ticked, "-" rejected, " " pending
    return out


def save(profile, data):
    j, md = paths(profile)
    keep = ticks(profile)
    with open(j + ".part", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(j + ".part", j)
    lines = [f"# Job shortlist ({len(data['jobs'])} pending, updated {today(profile)})", "",
             "Tick the jobs to apply to (`- [x]`), mark jobs you never want with `- [-]`, save, then run",
             "`/job-autopilot apply`. Unmarked jobs stay here for later.", ""]
    for job in sorted(data["jobs"], key=lambda x: (x.get("priority_group") or 99, x["id"])):
        mark = keep.get(job["id"], " ")
        where = " · ".join(x for x in (job.get("location"), job.get("pay")) if x)
        lines.append(f"- [{mark}] **#{job['id']}** {job['company']} — {job['job_title']}"
                     + (f" ({where})" if where else "") + f" · [posting]({job['job_url']})")
        lines.append(f"  - Resume: {job.get('base_resume', '?')} · Fit: {job.get('fit', '')}")
        extra = " · ".join(x for x in (f"Group {job['priority_group']}" if job.get("priority_group") else "",
                                       f"Source: {job['source']}" if job.get("source") else "",
                                       f"Posted: {job['date_posted']}" if job.get("date_posted") else "",
                                       f"Apply via: {job['apply_route']}" if job.get("apply_route") else "",
                                       f"Note: {job['blockers']}" if job.get("blockers") else "") if x)
        lines.append(f"  - {extra}")
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def norm(s):
    return " ".join((s or "").split()).casefold()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--profile", default="job-autopilot.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("add").add_argument("--json", required=True)
    sub.add_parser("has").add_argument("--url", required=True)
    sub.add_parser("render")
    sub.add_parser("selected").add_argument("--ids", default="")
    sub.add_parser("rejected")
    sub.add_parser("done").add_argument("--id", type=int, required=True)
    sub.add_parser("list")
    a = p.parse_args()
    profile = load_profile(a.profile)
    data = load(profile)

    if a.cmd == "add":
        job = json.loads(a.json)
        unknown = set(job) - set(FIELDS)
        if unknown:
            sys.exit(f"unknown fields: {sorted(unknown)}")
        missing = [k for k in ("company", "job_title", "job_url") if not job.get(k)]
        if missing:
            sys.exit(f"missing fields: {missing}")
        for j in data["jobs"]:
            if norm(j["job_url"]) == norm(job["job_url"]) or \
                    (norm(j["company"]) == norm(job["company"]) and norm(j["job_title"]) == norm(job["job_title"])):
                print(json.dumps({"listed": False, "already": j["id"]})); sys.exit(1)
        job["id"] = data["next_id"]; job["added"] = str(today(profile))
        data["next_id"] += 1; data["jobs"].append(job)
        save(profile, data)
        print(json.dumps({"listed": True, "id": job["id"]}))
    elif a.cmd == "has":
        hit = next((j["id"] for j in data["jobs"] if norm(j["job_url"]) == norm(a.url)), None)
        print(json.dumps({"listed": hit is not None, "id": hit}))
        sys.exit(1 if hit else 0)
    elif a.cmd == "render":
        save(profile, data); print(json.dumps({"pending": len(data["jobs"])}))
    elif a.cmd == "selected":
        if a.ids:
            want = {int(x) for x in re.split(r"[,\s]+", a.ids.strip()) if x}
        else:
            want = {i for i, m in ticks(profile).items() if m == "x"}
        jobs = sorted((j for j in data["jobs"] if j["id"] in want), key=lambda x: (x.get("priority_group") or 99, x["id"]))
        print(json.dumps(jobs, indent=1))
    elif a.cmd == "rejected":
        rej = {i for i, m in ticks(profile).items() if m == "-"}
        print(json.dumps([j for j in data["jobs"] if j["id"] in rej], indent=1))
    elif a.cmd == "done":
        before = len(data["jobs"])
        data["jobs"] = [j for j in data["jobs"] if j["id"] != a.id]
        save(profile, data)
        print(json.dumps({"removed": before != len(data["jobs"]), "pending": len(data["jobs"])}))
    elif a.cmd == "list":
        print(json.dumps(data["jobs"], indent=1))
    if a.cmd in ("add", "done", "render"):   # keep the Excel tracker's Shortlist sheet in step
        from excel_tracker import refresh
        refresh(a.profile)


if __name__ == "__main__":
    main()
