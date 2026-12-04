"""Run every job-autopilot script in the project's .venv (built by ./claude.sh) when it exists.

Imported first by each script: if the current interpreter is not <project>/.venv/bin/python and that venv exists,
re-execute the same command with it (only once ./claude.sh has installed the pyproject.toml packages there). Lets SKILL.md call plain `python3 ...` and still get pyyaml/reportlab/python-docx.
"""
import glob
import os
import sys

_PROJECT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
_CANDIDATES = [os.path.join(_PROJECT, ".venv", "bin", "python"), os.path.join(_PROJECT, ".venv", "Scripts", "python.exe")]


def ensure_venv():
    if os.environ.get("JOB_AUTOPILOT_NO_VENV"):
        return
    venv = os.path.join(_PROJECT, ".venv")
    ready = glob.glob(os.path.join(venv, "lib", "python*", "site-packages", "reportlab")) + \
        glob.glob(os.path.join(venv, "Lib", "site-packages", "reportlab"))
    if not ready:   # venv missing or packages not installed yet: stay on the current interpreter
        return
    for py in _CANDIDATES:
        if os.path.exists(py):
            if os.path.realpath(sys.prefix) != os.path.realpath(os.path.join(_PROJECT, ".venv")):
                os.environ["JOB_AUTOPILOT_NO_VENV"] = "1"   # never loop
                os.execv(py, [py] + sys.argv)
            return


ensure_venv()
