#!/usr/bin/env python3
"""Ensure every video in a topic folder starts on a thumbnail, never a black screen.

  python scripts/first_frame_cover.py embed outputs/inferenetes-videos/<slug>   # add MP4 cover art
  python scripts/first_frame_cover.py check outputs/inferenetes-videos/<slug>   # verify; exit 1 on any FAIL

embed: main video  <- thumbnails/thumbnail_A_*.png (1280x720)
       each Short  <- its own frame 0 (extracted PNG)
       Stream-copies video/audio (no re-encode), adds an attached_pic stream, +faststart.
check: frame 0 must contain bright content (YMAX >= 180, i.e. white title text) and be
       at least 60 % as bright as the frame at 1.0 s; an attached_pic stream must exist.
       Frame-0 PNGs are written to src/first_frames/ for a visual look.
Needs ffmpeg + ffprobe on PATH.
"""
import json, subprocess, sys, shutil
from pathlib import Path

def run(*a):
    return subprocess.run(a, capture_output=True, text=True)

def videos(topic: Path):
    return sorted(p for p in list(topic.glob("*.mp4")) + list((topic / "shorts").glob("*.mp4")))

def has_cover(mp4: Path) -> bool:
    r = run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(mp4))
    return any(s.get("disposition", {}).get("attached_pic") == 1
               for s in json.loads(r.stdout or "{}").get("streams", []))

def frame_stats(mp4: Path, t: float):
    r = run("ffmpeg", "-v", "error", "-ss", str(t), "-i", str(mp4), "-map", "0:v:0", "-frames:v", "1",
            "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-")
    st = {}
    for line in r.stdout.splitlines():
        if "lavfi.signalstats.YAVG=" in line: st["yavg"] = float(line.split("=")[1])
        if "lavfi.signalstats.YMAX=" in line: st["ymax"] = float(line.split("=")[1])
    return st

def extract_frame0(mp4: Path, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    run("ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-map", "0:v:0", "-frames:v", "1", str(out))
    return out

def embed(topic: Path):
    thumbs = sorted((topic / "thumbnails").glob("thumbnail_A_*.png"))
    for mp4 in videos(topic):
        is_short = mp4.parent.name == "shorts"
        if is_short:
            if frame_stats(mp4, 0).get("ymax", 0) < 180:
                print(f"FAIL {mp4.name}: frame 0 is black; fix the render (no fade-in) before embedding"); continue
            cover = extract_frame0(mp4, topic / "src" / "first_frames" / f"{mp4.stem}_cover.png")
        elif thumbs:
            cover = thumbs[0]
        else:
            print(f"SKIP {mp4.name}: no thumbnails/thumbnail_A_*.png"); continue
        tmp = mp4.with_suffix(".cover.tmp.mp4")
        r = run("ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-i", str(cover),
                "-map", "0:v:0", "-map", "0:a?", "-map", "0:s?", "-map", "1:v:0",
                "-c", "copy", "-c:v:1", "png", "-disposition:v:1", "attached_pic",
                "-movflags", "+faststart", str(tmp))
        if r.returncode:
            print(f"FAIL embed {mp4.name}: {r.stderr.strip()[:300]}"); tmp.unlink(missing_ok=True); continue
        shutil.move(str(tmp), str(mp4))   # overwrite in place (no delete permission needed)
        print(f"OK   {mp4.name} <- cover {cover.name}")

def check(topic: Path) -> int:
    bad = 0
    vids = videos(topic)
    if not vids: print(f"FAIL no .mp4 found under {topic}"); return 1
    for mp4 in vids:
        f0, f1 = frame_stats(mp4, 0), frame_stats(mp4, 1.0)
        extract_frame0(mp4, topic / "src" / "first_frames" / f"{mp4.stem}_frame0.png")
        problems = []
        if f0.get("ymax", 0) < 180: problems.append(f"frame 0 looks black/blank (YMAX={f0.get('ymax')})")
        if f1.get("yavg") and f0.get("yavg", 0) < 0.6 * f1["yavg"]:
            problems.append(f"frame 0 darker than t=1s (fade-in?) YAVG {f0.get('yavg')} vs {f1['yavg']}")
        if not has_cover(mp4): problems.append("no embedded cover art (run embed)")
        bad += bool(problems)
        print(("FAIL " if problems else "PASS ") + str(mp4.relative_to(topic)) + ("" if not problems else ": " + "; ".join(problems)))
    return 1 if bad else 0

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("embed", "check"):
        sys.exit(__doc__)
    topic = Path(sys.argv[2])
    if sys.argv[1] == "embed": embed(topic)
    else: sys.exit(check(topic))
