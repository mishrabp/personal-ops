"""Run youtube-playlist scripts in the project's .venv (built by ./claude.sh) once the Google API packages are there.

Imported first by each script: if the current interpreter is not <project>/.venv's python and that venv has
googleapiclient installed, re-execute the same command with it. Lets SKILL.md call plain `python3 ...`.
"""
import glob
import os
import sys

_PROJECT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
_CANDIDATES = [os.path.join(_PROJECT, ".venv", "bin", "python"), os.path.join(_PROJECT, ".venv", "Scripts", "python.exe")]


def ensure_venv():
    if os.environ.get("YT_PLAYLIST_NO_VENV"):
        return
    venv = os.path.join(_PROJECT, ".venv")
    ready = glob.glob(os.path.join(venv, "lib", "python*", "site-packages", "googleapiclient")) + \
        glob.glob(os.path.join(venv, "Lib", "site-packages", "googleapiclient"))
    if not ready:
        return
    for py in _CANDIDATES:
        if os.path.exists(py):
            if os.path.realpath(sys.prefix) != os.path.realpath(venv):
                os.environ["YT_PLAYLIST_NO_VENV"] = "1"   # never loop
                os.execv(py, [py] + sys.argv)
            return


ensure_venv()
