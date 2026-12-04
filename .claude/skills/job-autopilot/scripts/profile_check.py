#!/usr/bin/env python3
"""Validate a job-autopilot profile. Exit 1 and list problems if anything is missing.

Usage: profile_check.py job-autopilot.yaml
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)
from _common import get, load_profile, resumes  # noqa: E402

REQUIRED = ["identity.first_name", "identity.last_name", "identity.email", "identity.phone",
            "identity.resume_location", "work_authorization.authorized_in_us",
            "work_authorization.needs_sponsorship_now_or_future", "years_experience",
            "education", "search.title_groups", "limits.daily_cap"]


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            if not str(k).startswith("_"):
                yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, node


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    p = load_profile(sys.argv[1])
    problems = [f"missing: {k}" for k in REQUIRED if get(p, k) in (None, "", [], {})]
    problems += [f"placeholder: {k}" for k, v in walk(p) if isinstance(v, str) and "CHANGE_ME" in v]
    base = resumes(p)
    if not base:
        problems.append(f"no resumes: put them in {get(p, 'resumes_dir') or 'contexts/resumes'} or list them under resumes:")
    for r in base:
        if not os.path.isfile(r["file"]):
            problems.append(f"resume file not found: {r['file']}")
        elif not r["use_for"]:
            problems.append(f"resume has no use_for (which jobs it targets): {r['file']}")
    phone = str(get(p, "identity.phone", "") or "")
    if "555-5555" in phone or "(555)" in phone:
        problems.append("placeholder: identity.phone (still the example number)")
    if str(get(p, "identity.email", "") or "").lower().endswith("@example.com"):
        problems.append("placeholder: identity.email (still an example.com address)")
    years = get(p, "years_experience")
    if isinstance(years, dict):
        bad = [k for k, v in years.items() if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0]
        problems += [f"years_experience.{k} must be a positive number" for k in bad]
    elif years not in (None, "", [], {}):
        problems.append("years_experience must be a mapping like {total_it: 12, kubernetes: 5}")
    for i, g in enumerate(get(p, "search.title_groups", []) or []):
        if not (g or {}).get("titles"):
            problems.append(f"search.title_groups[{i}] has no titles")
    cap = get(p, "limits.daily_cap", 0)
    if not isinstance(cap, int) or cap < 1:
        problems.append("limits.daily_cap must be a positive integer")
    if problems:
        print("Profile is not ready:\n  " + "\n  ".join(problems))
        sys.exit(1)
    groups = [g.get("name", f"group {i+1}") for i, g in enumerate(get(p, "search.title_groups"))]
    print(f"Profile OK: {p['identity']['first_name']} {p['identity']['last_name']}; "
          f"{len(base)} base resume(s); title groups: {', '.join(groups)}; daily cap {cap}")
    for r in base:
        print(f"  resume: {r['name']}  ->  use for: {r['use_for']}")


if __name__ == "__main__":
    main()
