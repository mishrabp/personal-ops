"""Shared helpers: profile loading and paths."""
import datetime
import os
import sys

try:
    import yaml  # PyYAML
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: run ./claude.sh (installs the pyproject.toml packages into .venv)")


def load_profile(path):
    if not os.path.exists(path):
        sys.exit(f"Profile not found: {path}")
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    data["_base_dir"] = os.path.dirname(os.path.abspath(path))
    return data


def get(d, dotted, default=None):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def resolve(profile, rel):
    return rel if os.path.isabs(rel) else os.path.join(profile["_base_dir"], rel)


def today(profile):
    tz_name = get(profile, "limits.timezone")
    if tz_name:
        try:
            from zoneinfo import ZoneInfo
            return datetime.datetime.now(ZoneInfo(tz_name)).date()
        except Exception:
            print(f"warning: timezone {tz_name!r} unavailable (on Windows: pip install tzdata); "
                  "using local time", file=sys.stderr)
    return datetime.date.today()


def parse_date(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


RESUME_EXTS = (".pdf", ".docx", ".md", ".txt")
SKIP_WORDS = ("old", "archive", "draft", "backup", "copy")
DEFAULT_RESUMES_DIR = "contexts/resumes"   # relative to the project root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def resumes(profile):
    """The base resumes to choose from: [{"file": abs path, "use_for": str, "name": str}].

    Explicit `resumes:` entries in the profile win. Otherwise every resume in `resumes_dir` (default
    contexts/resumes, relative to the project root) is used, except files whose name marks them old/archive/draft/
    backup/copy; `use_for` then comes from the file name after the last " - " (e.g. "DevOps Architect").
    """
    listed = get(profile, "resumes") or []
    if listed:
        return [{"file": resolve(profile, r.get("file", "")), "use_for": r.get("use_for", ""),
                 "name": os.path.basename(r.get("file", ""))} for r in listed]
    rel = get(profile, "resumes_dir") or DEFAULT_RESUMES_DIR
    folder = rel if os.path.isabs(rel) else os.path.join(PROJECT_ROOT, rel)
    out = []
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            stem, ext = os.path.splitext(f)
            words = stem.lower().replace("_", " ").replace("-", " ").split()
            if ext.lower() not in RESUME_EXTS or any(w in words for w in SKIP_WORDS):
                continue
            out.append({"file": os.path.join(folder, f), "use_for": stem.split(" - ")[-1].strip(), "name": f})
    return out
