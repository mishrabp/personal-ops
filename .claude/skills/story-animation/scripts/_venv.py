"""Run story-animation scripts in the project's .venv (built by ./claude.sh) once gradio_client is installed there.

Imported first by film.py: if the current interpreter is not <project>/.venv's python and that venv has gradio_client,
re-execute the same command with it. Lets SKILL.md and the film-* agents call plain `python3 ...`.
"""
import glob
import os
import sys

_PROJECT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
_CANDIDATES = [os.path.join(_PROJECT, ".venv", "bin", "python"), os.path.join(_PROJECT, ".venv", "Scripts", "python.exe")]


def ensure_venv():
    if os.environ.get("STORY_ANIMATION_NO_VENV"):
        return
    venv = os.path.join(_PROJECT, ".venv")
    ready = glob.glob(os.path.join(venv, "lib", "python*", "site-packages", "gradio_client")) + \
        glob.glob(os.path.join(venv, "Lib", "site-packages", "gradio_client"))
    if not ready:
        return
    for py in _CANDIDATES:
        if os.path.exists(py):
            if os.path.realpath(sys.prefix) != os.path.realpath(venv):
                os.environ["STORY_ANIMATION_NO_VENV"] = "1"   # never loop
                os.execv(py, [py] + sys.argv)
            return


ensure_venv()
