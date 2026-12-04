#!/usr/bin/env python3
"""One-time setup for the Infernetes video skill (idempotent; safe to re-run).

  python setup.py            # check tools, fetch Noto emoji PNGs and Kokoro model files
  python setup.py --check    # only report what is missing

Installs nothing system-wide. Python deps: pip install -r requirements.txt
Downloads (gitignored, not committed):
  assets/emoji/img/google/64/*.png      from npm package emoji-datasource-google@15.1.2 (Noto, Apache-2.0 / OFL)
  ~/.cache/infernetes/kokoro/           kokoro-v1.0.onnx + voices-v1.0.bin (or $KOKORO_DIR)
"""
import io, os, shutil, subprocess, sys, tarfile, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
EMOJI = HERE.parent / "assets" / "emoji" / "img" / "google" / "64"
EMOJI_TGZ = "https://registry.npmjs.org/emoji-datasource-google/-/emoji-datasource-google-15.1.2.tgz"
KOKORO_DIR = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "infernetes" / "kokoro"))
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"

def ok(b, msg): print(("  OK   " if b else "  MISS ") + msg); return b

def check():
    good = True
    good &= ok(shutil.which("ffmpeg") is not None, "ffmpeg on PATH")
    good &= ok(shutil.which("ffprobe") is not None, "ffprobe on PATH")
    for mod in ("cairo|cairocffi", "numpy", "soundfile", "kokoro_onnx"):
        found = None
        for m in mod.split("|"):
            try: __import__(m); found = m; break
            except (ImportError, OSError): pass
        if found: ok(True, f"python module {found}")
        else: good &= ok(False, f"python module {mod.replace('|', ' or ')}  (pip install -r requirements.txt)")
    try:
        sys.path.insert(0, str(HERE)); from house_style import cairo
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10); c = cairo.Context(s); c.select_font_face("Inter")
        out = subprocess.run(["fc-list", ":family=Inter"], capture_output=True, text=True).stdout if shutil.which("fc-list") else "?"
        ok(bool(out.strip()), "Inter font installed (fonts.google.com/specimen/Inter) " + ("" if out.strip() else "- falls back to a default sans"))
    except Exception: pass
    good &= ok(EMOJI.exists() and any(EMOJI.glob("*.png")), f"Noto emoji PNGs in {EMOJI}")
    good &= ok(all((KOKORO_DIR / f).exists() for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin")), f"Kokoro model in {KOKORO_DIR}")
    return good

def fetch():
    if not (EMOJI.exists() and any(EMOJI.glob("*.png"))):
        print("fetching Noto emoji PNGs ...")
        data = urllib.request.urlopen(EMOJI_TGZ).read()
        EMOJI.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as tf:
            for m in tf.getmembers():
                if m.isfile() and m.name.startswith("package/img/google/64/") and m.name.endswith(".png"):
                    (EMOJI / Path(m.name).name).write_bytes(tf.extractfile(m).read())
    KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (KOKORO_DIR / f).exists():
            print(f"fetching {f} ..."); urllib.request.urlretrieve(KOKORO_URL + f, KOKORO_DIR / f)

if __name__ == "__main__":
    if "--check" not in sys.argv: fetch()
    sys.exit(0 if check() else 1)
