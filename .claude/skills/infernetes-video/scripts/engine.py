#!/usr/bin/env python3
"""Infernetes video engine: one topic script in, every rendered deliverable out.

A topic lives in outputs/inferenetes-videos/<slug>/ and its code in outputs/inferenetes-videos/<slug>/src/script.py, which defines:
    MAIN    = Video(...)            # the long-form 16:9 video
    SHORTS  = [Video(..., vertical=True), ...]   # 2-3 Shorts
    THUMBS  = [dict(...), dict(...), dict(...)]  # title_card() kwargs for thumbnails A, B, C
    SOURCES = [("Publisher", "Title", "short.url"), ...]

Commands (run from anywhere; paths are resolved from script.py):
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py tts        # Kokoro narration -> src/audio/kokoro/, and (if the
                                                                                # Chatterbox env exists) starts the cloned-voice workers
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py clone      # start/resume the cloned-voice workers, print progress
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py voiceover  # write voiceover.txt + map + run_voiceover.bat (cloned-tts)
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py render [--voice kokoro|cloned|cloned-tts] [--jobs N] [--only main|shorts|thumbs] [--preview SECONDS]
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py all    [--voice kokoro|cloned|cloned-tts] [--jobs N]
    python engine.py outputs/inferenetes-videos/<slug>/src/script.py frames T1 T2 ...   # PNG stills of the main video at those seconds

render writes: <slug>.mp4, <slug>.en.srt, shorts/shortN_<slug>.mp4 (+ .srt), thumbnails/thumbnail_{A,B,C}_<slug>.png,
               src/build/chapters.json, src/build/glossary.json, src/build/timeline.json
Then run: python first_frame_cover.py embed outputs/inferenetes-videos/<slug> && python first_frame_cover.py check outputs/inferenetes-videos/<slug>

Timing (Kokoro): 0.5 s lead-in, >=0.8 s between captions/steps, >=1.2 s tail per scene and between chapters, with an enforced 900 s maximum for every standalone video.
Timing (cloned): src/audio/cloned/<key>.wav per caption line in Bibhu's voice, made by voice/clone_worker.py (parallel
                 workers, background). Default INFERNETES_CLONE_MODE=convert: each male Kokoro line is converted with
                 ChatterboxVC once `tts` has finished; speak: ChatterboxTTS reads the text directly. Same timing rules
                 as Kokoro. render waits for a running worker to finish.
Timing (cloned-tts): src/audio/scene_NNN.wav per narrated scene (order = voiceover.txt), from synthesize.py (Chatterbox
                 TTS); sentence cues come from its digital-silence gaps, falling back to character share.
"""
from __future__ import annotations
import hashlib, importlib.util, json, math, os, re, subprocess, sys, shutil, urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import house_style  # noqa: E402
cairo = house_style.cairo   # pycairo, or cairocffi with the same API (see house_style.py)
house_style.EMOJI_DIR = os.environ.get("INFERNETES_EMOJI_DIR", str(HERE.parent / "assets" / "emoji" / "img" / "google" / "64"))
from house_style import *   # noqa: E402,F401  (W, H, FPS, palette, Draw, chrome, title_card, Seq, M, N, emoji, ramp, win ...)

SR = 24000
LEAD, GAP, TAIL, CHAPTER_EXTRA = 0.5, 0.8, 1.2, 1.2
MAX_VIDEO_DURATION_S = 900.0
OPENING_S, HOOK_S, SOURCES_S, SHORT_END_S = 3.0, 0.6, 9.0, 2.0
TERM_S = 3.6
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_DIR = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "infernetes" / "kokoro"))
# Presenter profile (photo + approved intros/disclaimer), workspace-relative like outputs/
PROFILE_DIR = Path(os.environ.get("INFERNETES_PROFILE_DIR", Path.cwd() / "contexts" / "profile"))
PROFILE_PHOTO = PROFILE_DIR / "profile.jpg"
# Cloned voice: Chatterbox env + reference WAV live in the voice folder (built by ./claude.sh)
VOICE_DIR = Path(os.environ.get("INFERNETES_VOICE_DIR", Path.cwd() / "contexts" / "voice"))
CLONE_LOCK = ".clone.lock"
CLONE_MODE = os.environ.get("INFERNETES_CLONE_MODE", "convert")   # convert = male Kokoro -> Bibhu (ChatterboxVC); speak = ChatterboxTTS
KOKORO_VOICE = os.environ.get("INFERNETES_KOKORO_VOICE", "hm_omega")   # Indian male: converts closest to Bibhu's voice


# ============================================================================ data model
@dataclass
class Scene:
    """One narrated beat. `lines` are the captions (written form). `say` optionally overrides the spoken form per line.
    draw(d, t, s): d = Draw, t = seconds since scene start, s = SceneCtx (s.at(i), s.k, s.dur, s.end(i), s.w, s.h).
    terms: [(term, one-line definition, line_index)] -> term card on screen for 3.6 s from that line + glossary entry."""
    chapter: int
    title: str
    lines: list[str] = field(default_factory=list)
    draw: Optional[Callable] = None
    say: Optional[list[str]] = None
    terms: list = field(default_factory=list)
    silent: float = 0.0          # >0: silent scene of this length (no captions/chrome unless chrome=True)
    chrome: Optional[bool] = None
    kind: str = "scene"          # scene | opening | hook | sources | end


@dataclass
class Video:
    slug: str
    series: str                  # header eyebrow, e.g. "AKS · GATEWAY API"
    chapters: list[str]          # chapter names (index = Scene.chapter)
    scenes: list[Scene]
    vertical: bool = False
    opening: Optional[dict] = None   # main: title_card kwargs (same as thumbnail A) -> 3.0 s silent starting banner
    hook: Optional[dict] = None      # short: dict(kicker, title, draw=fn(d) optional) -> fully drawn frame 0, held 0.6 s
    sources: Optional[list] = None   # main: auto "Sources & References" slide at the end
    name: str = "main"

    @property
    def size(self): return (1080, 1920) if self.vertical else (1920, 1080)


@dataclass
class SceneCtx:
    dur: float
    starts: list
    ends: list
    k: int
    w: int
    h: int
    def at(self, i):  return self.starts[i] if 0 <= i < len(self.starts) else (self.starts[-1] if self.starts else 0.0)
    def end(self, i): return self.ends[i] if 0 <= i < len(self.ends) else self.dur


# ============================================================================ helpers
def load_script(path: Path):
    spec = importlib.util.spec_from_file_location("topic_script", path)
    m = importlib.util.module_from_spec(spec); sys.modules["topic_script"] = m; spec.loader.exec_module(m)
    m.MAIN.name = "main"
    for i, s in enumerate(getattr(m, "SHORTS", []), 1):
        if s.name == "main": s.name = f"short{i}"
    return m

def pronunciations(src: Path):
    p = {}
    for f in (HERE / "voice" / "pronunciations.json", src / "pronunciations.json"):
        if f.exists(): p.update(json.loads(f.read_text(encoding="utf-8")))
    return p

def spoken(text, pron):
    for term, sayit in sorted(pron.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(rf"(?<!\w){re.escape(term)}(?!\w)", sayit, text)
    return text

def narrated(v: Video):
    return [s for s in v.scenes if s.lines and not s.silent]

def fmt_ts(t, srt=True):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",") if srt else f"{int(m):02d}:{int(s):02d}" if h < 1 else f"{int(h)}:{int(m):02d}:{int(s):02d}"

def read_wav(p: Path):
    import soundfile as sf
    a, sr = sf.read(str(p), dtype="float32", always_2d=False)
    if a.ndim > 1: a = a.mean(axis=1)
    if sr != SR:
        n = int(len(a) * SR / sr); a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return a

def write_wav(p: Path, a):
    """atomic: the cloned-voice converter watches these folders and must never read a half-written file"""
    import soundfile as sf
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part"); sf.write(str(tmp), a, SR, format="WAV"); os.replace(tmp, p)


# ============================================================================ built-in scenes
def full_scenes(v: Video):
    """the scenes actually rendered: opening/hook prepended, sources/end card appended"""
    out = []
    if not v.vertical and v.opening:
        out.append(Scene(0, "", silent=OPENING_S, kind="opening"))
    if v.vertical and v.hook:
        out.append(Scene(0, "", silent=HOOK_S, kind="hook"))
    out += v.scenes
    if not v.vertical and v.sources is not None:
        n = len(v.sources)
        out.append(Scene(len(v.chapters) - 1, "", silent=max(SOURCES_S, 4 + 0.7 * n), kind="sources"))
    if v.vertical:
        out.append(Scene(v.scenes[-1].chapter if v.scenes else 0, "", silent=SHORT_END_S, kind="end"))
    return out

def draw_opening(d, v: Video):
    title_card(d, **v.opening)
    d.text("Infernetes", W - 60, H - 40, 20, WHITE, 0.28, F_UI, True, 'r')

def draw_hook(d, v: Video, w, h):
    hk = v.hook
    d.text(hk.get("kicker", v.series).upper(), 70, 300, 30, CYAN, 1, F_UI, True, 'l', 6)
    for i, ln in enumerate(d.wrap(hk["title"], 84, w - 140)):
        d.text(ln, 66, 420 + i * 98, 84, WHITE, 1, F_UI, True)
    if hk.get("draw"): hk["draw"](d)
    d.text("Infernetes", w - 60, 1660, 28, WHITE, 0.28, F_UI, True, 'r')

def draw_sources(d, v: Video, t):
    d.text("SOURCES & REFERENCES", 86, 110, 22, CYAN, 1, F_UI, True, 'l', 4.4)
    d.text("Where this video comes from", 84, 170, 46, WHITE, 1, F_UI, True)
    items = list(v.sources) + [("Infernetes", "Additional explanation (general knowledge)", "")]
    size = 26 if len(items) <= 10 else 21
    lh = size * 2.3
    for i, (pub, title, url) in enumerate(items):
        y = 270 + i * lh
        a = ramp(t, 0.15 + i * 0.08, 0.3)
        d.dot(100, y - size * 0.35, 6, CYAN, a)
        x = 124 + d.text(f"{pub} · ", 124, y, size, WHITE, a, F_UI, True)
        x += d.text(title, x, y, size, MUTED, a, F_UI, False)
        if url: d.mono("  " + url, x, y, size - 3, AMBER, a)
    d.text("Infernetes", W - 60, H - 40, 20, WHITE, 0.28, F_UI, True, 'r')

def draw_short_end(d, w, h):
    d.text("Sources in the full video", w / 2, h / 2 - 20, 58, WHITE, 1, F_UI, True, 'c')
    d.text("link in the description ↓", w / 2, h / 2 + 60, 40, CYAN, 1, F_UI, True, 'c')
    d.text("Infernetes", w - 60, 1660, 28, WHITE, 0.28, F_UI, True, 'r')

def term_card(d, term, definition, a, w=W, vertical=False):
    """on-screen definition card shown at a term's first use (top-right under the chapter dashes)"""
    if a <= 0.003: return
    size, dsize = (30, 24) if not vertical else (40, 32)
    maxw = 560 if not vertical else 900
    lines = d.wrap(definition, dsize, maxw, F_UI, False)
    cw = max(d.tw(term, size), max(d.tw(l, dsize, F_UI, False) for l in lines)) + 60
    head = 34 + size + 10                      # eyebrow + term line
    ch = head + len(lines) * dsize * 1.4 + 24
    x0, y0 = (w - 70 - cw, 96) if not vertical else ((w - cw) / 2, 470)
    d.soft_glow(x0, y0, cw, ch, 16, AMBER, a)
    d.rrect(x0, y0, cw, ch, 16, PANEL, a * 0.97, AMBER, 0.9, 2.5)
    d.text("TERM", x0 + 30, y0 + 32, 16, AMBER, a, F_UI, True, 'l', 3.5)
    d.text(term, x0 + 30, y0 + head - 6, size, WHITE, a, F_UI, True)
    for i, l in enumerate(lines):
        d.text(l, x0 + 30, y0 + head + (i + 1) * dsize * 1.4 - 4, dsize, MUTED, a, F_UI, False)


# ============================================================================ narration
def kokoro():
    from kokoro_onnx import Kokoro
    KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = KOKORO_DIR / f
        if not p.exists():
            print(f"downloading {f} -> {p}"); urllib.request.urlretrieve(KOKORO_URL + f, p)
    return Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))

def voice_python():
    for p in (VOICE_DIR / ".venv" / "bin" / "python", VOICE_DIR / ".venv" / "Scripts" / "python.exe"):
        if p.exists(): return p
    return None

def voice_reference():
    cfg = HERE / "voice" / "voice_settings.json"
    name = json.loads(cfg.read_text(encoding="utf-8")).get("reference_wav", "bibhu_voice_reference.wav") if cfg.exists() else "bibhu_voice_reference.wav"
    for p in (VOICE_DIR / name, HERE / "voice" / name):
        if p.exists(): return p
    return None

def converter_pid(src: Path):
    lock = src / "audio" / "cloned" / CLONE_LOCK
    try:
        pid = int(lock.read_text().strip()); os.kill(pid, 0); return pid
    except (OSError, ValueError):
        return None

def write_clone_lines(script_mod, src: Path):
    """audio/cloned/lines.json (jobs for clone_worker.py, script order) + manifest.json (caption line -> WAV).
    CLONE_MODE convert: each job converts the line's male Kokoro WAV (needs a finished `tts`); speak: text only."""
    ref = voice_reference(); pron = pronunciations(src)
    out = src / "audio" / "cloned"; out.mkdir(parents=True, exist_ok=True)
    tag = ref.name if ref else "none"
    kman = {}
    if CLONE_MODE == "convert":
        kf = src / "audio" / "kokoro" / "manifest.json"
        if not kf.exists(): return False
        kman = json.loads(kf.read_text(encoding="utf-8"))
    manifest, jobs, seen = {}, [], set()
    for v in [script_mod.MAIN] + list(getattr(script_mod, "SHORTS", [])):
        for sc in narrated(v):
            for li, line in enumerate(sc.lines):
                text = spoken((sc.say[li] if sc.say and li < len(sc.say) else line), pron)
                key = f"{v.name}|{line}|{text}"
                if CLONE_MODE == "convert":
                    if key not in kman or not (src / "audio" / "kokoro" / kman[key]).exists(): return False
                    srcwav = src / "audio" / "kokoro" / kman[key]
                    f = hashlib.sha1(f"vc|{tag}|{kman[key]}".encode()).hexdigest()[:16] + ".wav"
                    job = {"file": f, "text": text, "source": str(srcwav)}
                else:
                    f = hashlib.sha1(f"chatterbox|{tag}|{text}".encode()).hexdigest()[:16] + ".wav"
                    job = {"file": f, "text": text}
                manifest[key] = f
                if f not in seen: seen.add(f); jobs.append(job)
    (out / "lines.json").write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return True

def start_converter(src: Path, quiet=False):
    """start voice/clone_worker.py in the Chatterbox env, detached, so it outlives this command. Returns True if running."""
    py, ref = voice_python(), voice_reference()
    if py is None or ref is None:
        if not quiet: print(f"cloned voice: skipped (no Chatterbox env in {VOICE_DIR}/.venv or no reference WAV; run ./claude.sh)")
        return False
    pid = converter_pid(src)
    if pid:
        if not quiet: print(f"cloned voice: converter already running (pid {pid})")
        return True
    cloned = src / "audio" / "cloned"; cloned.mkdir(parents=True, exist_ok=True)
    log = open(cloned / "clone.log", "a")
    pr = subprocess.Popen([str(py), str(HERE / "voice" / "clone_worker.py"), str(cloned), "--ref", str(ref)],
                          stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                          env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONWARNINGS": "ignore"})
    print(f"cloned voice: {'converting male Kokoro lines' if CLONE_MODE == 'convert' else 'speaking every line'} to {ref.name} in the background (pid {pr.pid}, log {cloned / 'clone.log'})")
    return True

def cloned_progress(script_mod, src: Path):
    """(converted, total) caption lines for the current script"""
    mf = src / "audio" / "cloned" / "manifest.json"
    if not mf.exists(): return 0, 0
    files = set(json.loads(mf.read_text(encoding="utf-8")).values())
    return sum((src / "audio" / "cloned" / f).exists() for f in files), len(files)

def convert_cmd(script_mod, src: Path):
    if not write_clone_lines(script_mod, src): sys.exit("cloned voice: Kokoro narration incomplete; run `tts` first.")
    running = start_converter(src)
    done, total = cloned_progress(script_mod, src)
    print(f"cloned voice: {done}/{total} lines ready" + ("" if running or done == total else " (voice worker not running)"))

def tts(script_mod, src: Path, force=False):
    """Kokoro KOKORO_VOICE (Indian male hm_omega by default), speed 1.0, en-us; one WAV per caption line, cached by voice + text.
    Bibhu's cloned voice (if the Chatterbox env exists) starts first in the background: it speaks the same lines directly."""
    pron = pronunciations(src); out = src / "audio" / "kokoro"; out.mkdir(parents=True, exist_ok=True)
    if CLONE_MODE == "speak": write_clone_lines(script_mod, src); start_converter(src)   # speak needs no Kokoro: start now
    model = None; manifest = {}
    mf = out / "manifest.json"
    if mf.exists() and not force: manifest = json.loads(mf.read_text(encoding="utf-8"))
    for v in [script_mod.MAIN] + list(getattr(script_mod, "SHORTS", [])):
        for si, sc in enumerate(narrated(v)):
            for li, line in enumerate(sc.lines):
                text = spoken((sc.say[li] if sc.say and li < len(sc.say) else line), pron)
                key = hashlib.sha1(f"{KOKORO_VOICE}|1.0|{text}".encode()).hexdigest()[:16]
                p = out / f"{key}.wav"
                if not p.exists():
                    model = model or kokoro()
                    samples, sr = model.create(text, voice=KOKORO_VOICE, speed=1.0, lang="en-us")
                    a = np.asarray(samples, dtype=np.float32)
                    if sr != SR: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
                    write_wav(p, a)
                    print(f"[{v.name}] {si+1}.{li+1} {len(a)/SR:4.1f}s  {line[:70]}")
                manifest[f"{v.name}|{line}|{text}"] = p.name
    mf.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"kokoro narration ready in {out}")
    if CLONE_MODE == "convert" and write_clone_lines(script_mod, src): start_converter(src)   # male Kokoro first, then convert
    if converter_pid(src):
        done, total = cloned_progress(script_mod, src)
        print(f"cloned voice: {done}/{total} lines ready so far; still working in the background")

def write_voiceover(script_mod, src: Path):
    """cloned-voice hand-off: voiceover.txt (one narrated scene per paragraph, MAIN then each Short), map, .bat"""
    paras, mp, n = [], [], 0
    pron = pronunciations(src)   # same spoken forms as Kokoro (global + topic), so Chatterbox says the same words
    for v in [script_mod.MAIN] + list(getattr(script_mod, "SHORTS", [])):
        for si, sc in enumerate(narrated(v)):
            n += 1
            text = " ".join(spoken(sc.say[i] if sc.say and i < len(sc.say) else l, pron) for i, l in enumerate(sc.lines))
            paras.append(text); mp.append({"wav": f"scene_{n:03d}.wav", "video": v.name, "scene": si, "chapter": sc.chapter, "first_line": sc.lines[0]})
    (src / "voiceover.txt").write_text("\n\n".join(paras) + "\n", encoding="utf-8")
    (src / "voiceover_map.json").write_text(json.dumps(mp, indent=1), encoding="utf-8")
    slug = src.parent.name
    bat = ("@echo off\r\nREM Narrate outputs\\inferenetes-videos\\{slug} in Bibhu's cloned voice (Chatterbox).\r\n"
           "REM Voice folder = %INFERNETES_VOICE_DIR% if set, else <workspace>\\contexts\\voice (has synthesize.py, the venv and the reference WAV).\r\n"
           "if \"%INFERNETES_VOICE_DIR%\"==\"\" set \"INFERNETES_VOICE_DIR=%~dp0..\\..\\..\\contexts\\voice\"\r\n"
           "cd /d \"%INFERNETES_VOICE_DIR%\" || (echo Voice folder not found: %INFERNETES_VOICE_DIR% & pause & exit /b 1)\r\n"
           "if exist .venv\\Scripts\\activate.bat call .venv\\Scripts\\activate.bat\r\n"
           "python synthesize.py \"%~dp0voiceover.txt\" \"%~dp0audio\"\r\n"
           "echo.\r\necho Done. Tell Claude: \"audio is ready\".\r\npause\r\n").format(slug=slug)
    (src / "run_voiceover.bat").write_bytes(bat.encode("ascii", "replace"))
    print(f"wrote voiceover.txt ({n} scenes), voiceover_map.json, run_voiceover.bat in {src}")

def split_on_silence(a, min_gap=0.18, thresh=1e-4):
    """speech segments [(start_s, end_s)] separated by near-digital silence (synthesize.py's 0.25 s sentence gaps)"""
    quiet = np.abs(a) < thresh
    segs, start, run = [], None, 0
    g = int(min_gap * SR)
    for i in range(0, len(a), 240):
        q = quiet[i:i + 240].all()
        if not q and start is None: start = i
        if q and start is not None:
            run += 240
            if run >= g: segs.append((start / SR, (i - run + 240) / SR)); start, run = None, 0
        elif not q: run = 0
    if start is not None: segs.append((start / SR, len(a) / SR))
    return segs

def cues_from_scene_wav(a, lines):
    segs = split_on_silence(a)
    if len(segs) == len(lines):
        return [(s, e) for s, e in segs]
    t0 = segs[0][0] if segs else 0.0; t1 = segs[-1][1] if segs else len(a) / SR
    tot = sum(len(l) for l in lines) or 1; out, t = [], t0
    for l in lines:
        d = (t1 - t0) * len(l) / tot; out.append((t, t + d)); t += d
    return out


# ============================================================================ timeline
def build_timeline(script_mod, v: Video, src: Path, voice: str):
    """returns (scenes, scene_spans[(t0, dur)], cues[(t0, t1, text)], audio ndarray, terms[(t, term, defn)])"""
    scenes = full_scenes(v); pron = pronunciations(src)
    audio, spans, cues, terms = [], [], [], []
    t = 0.0
    manifest = {}
    line_dir = src / "audio" / ("kokoro" if voice == "kokoro" else "cloned")
    if voice in ("kokoro", "cloned"):
        mf = line_dir / "manifest.json"
        if not mf.exists(): sys.exit(f"No {voice} audio yet: run the `tts` command first.")
        manifest = json.loads(mf.read_text(encoding="utf-8"))
    else:
        mapf = src / "voiceover_map.json"
        if not mapf.exists(): sys.exit("No voiceover_map.json: run the `voiceover` command first.")
        vmap = [m for m in json.loads(mapf.read_text(encoding="utf-8")) if m["video"] == v.name]
    ni = 0
    for idx, sc in enumerate(scenes):
        if sc.silent or not sc.lines:
            n = int(round(sc.silent * SR)); audio.append(np.zeros(n, np.float32))
            spans.append((t, sc.silent, [], [])); t += sc.silent; continue
        parts = [np.zeros(int(LEAD * SR), np.float32)]; starts, ends = [], []; cur = LEAD
        if voice in ("kokoro", "cloned"):
            for li, line in enumerate(sc.lines):
                text = spoken((sc.say[li] if sc.say and li < len(sc.say) else line), pron)
                key = f"{v.name}|{line}|{text}"
                if key not in manifest: sys.exit(f"Missing {voice} audio for: {line!r} — rerun `tts`.")
                f = line_dir / manifest[key]
                if not f.exists(): sys.exit(f"STOP: cloned-voice line missing ({f}). Run `convert`; never fall back to Kokoro.")
                a = read_wav(f)
                if li: parts.append(np.zeros(int(GAP * SR), np.float32)); cur += GAP
                starts.append(cur); parts.append(a); cur += len(a) / SR; ends.append(cur)
        else:
            m = vmap[ni]
            p = src / "audio" / m["wav"]
            if not p.exists(): sys.exit(f"STOP: cloned-voice audio missing ({p}). Run run_voiceover.bat; never fall back to Kokoro.")
            a = read_wav(p)
            for s0, s1 in cues_from_scene_wav(a, sc.lines): starts.append(cur + s0); ends.append(cur + s1)
            parts.append(a); cur += len(a) / SR
        ni += 1
        nxt = scenes[idx + 1] if idx + 1 < len(scenes) else None
        tail = TAIL + (CHAPTER_EXTRA if nxt is not None and nxt.lines and nxt.chapter != sc.chapter else 0)
        parts.append(np.zeros(int(tail * SR), np.float32)); cur += tail
        audio.append(np.concatenate(parts))
        for li, line in enumerate(sc.lines):
            nxt_start = starts[li + 1] if li + 1 < len(starts) else cur - 0.05
            cues.append((t + starts[li], t + nxt_start, line))
        for term, defn, li in sc.terms:
            terms.append((t + starts[min(li, len(starts) - 1)], term, defn))
        spans.append((t, cur, starts, ends)); t += cur
    return scenes, spans, cues, np.concatenate(audio) if audio else np.zeros(1, np.float32), terms


# ============================================================================ rendering
def frame_fn(v: Video, scenes, spans, cues, terms):
    w, h = v.size
    narr_t0 = next((s[0] for sc, s in zip(scenes, spans) if sc.lines), 0.0)
    narr_t1 = max((s[0] + s[1] for sc, s in zip(scenes, spans) if sc.lines), default=1.0)
    nchap = len(v.chapters)

    def render(T, surf):
        ctx = cairo.Context(surf); d = Draw(ctx)
        i = 0
        while i + 1 < len(spans) and T >= spans[i + 1][0]: i += 1
        sc = scenes[i]; t0, dur, starts, ends = spans[i]; t = T - t0
        background(ctx, w, h)
        if sc.kind == "opening": draw_opening(d, v); return
        if sc.kind == "hook": draw_hook(d, v, w, h); return
        if sc.kind == "sources": draw_sources(d, v, t); return
        if sc.kind == "end": draw_short_end(d, w, h); return
        k = max([j for j, s in enumerate(starts) if t >= s - 0.05], default=0)
        if sc.draw: sc.draw(d, t, SceneCtx(dur, starts, ends, k, w, h))
        cap = None
        for c0, c1, txt in cues:
            if c0 - 0.05 <= T: cap = txt if T < c1 + 0.9 else None
        for tt, term, defn in terms:
            a = win(T, tt, tt + TERM_S, 0.3)
            if a > 0: term_card(d, term, defn, a, w, v.vertical)
        if sc.chrome is False: return
        title = f"{sc.chapter} · {sc.title}" if (sc.title and not v.vertical) else sc.title
        prog = (T - narr_t0) / max(narr_t1 - narr_t0, 1e-6)
        chrome(d, v.series, title, sc.chapter, nchap, prog, cap if sc.lines else None, w=w, h=h, vertical=v.vertical)
    return render

def _render_segment(args):
    script_path, vname, voice, f0, f1, out = args
    mod = load_script(Path(script_path)); src = Path(script_path).parent
    v = pick_video(mod, vname)
    scenes, spans, cues, _, terms = build_timeline(mod, v, src, voice)
    w, h = v.size; fn = frame_fn(v, scenes, spans, cues, terms)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    for f in range(f0, f1):
        fn(f / FPS, surf); surf.flush(); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()
    return out

def pick_video(mod, name):
    if name == "main": return mod.MAIN
    return next(s for s in mod.SHORTS if s.name == name)

def wait_for_cloned(mod, src: Path):
    """block until every caption line has its cloned twin; start/resume the converter if needed"""
    import time
    done, total = cloned_progress(mod, src)
    if total and done == total: return
    if not write_clone_lines(mod, src): sys.exit("STOP: Kokoro narration incomplete; run `tts` first.")
    if not start_converter(src): sys.exit("STOP: cloned voice requested but the Chatterbox env is missing. Run ./claude.sh; never fall back to Kokoro.")
    last = -1
    while True:
        done, total = cloned_progress(mod, src)
        if done == total: print(f"cloned voice: all {total} lines ready"); return
        if done != last: print(f"cloned voice: waiting for the voice workers, {done}/{total} lines", flush=True); last = done
        if not converter_pid(src) and not start_converter(src, quiet=True):
            sys.exit("STOP: the voice worker stopped before finishing; see src/audio/cloned/clone.log")
        time.sleep(10)

def render_video(script_path: Path, mod, v: Video, voice: str, jobs: int, out_mp4: Path, preview: float = 0):
    src = script_path.parent; build = src / "build"; build.mkdir(parents=True, exist_ok=True)
    scenes, spans, cues, audio, terms = build_timeline(mod, v, src, voice)
    full_total = len(audio) / SR
    if full_total > MAX_VIDEO_DURATION_S:
        sys.exit(
            f"STOP: {v.name} is {full_total:.1f}s ({full_total / 60:.2f} min), exceeding the strict 900-second limit. "
            "Split the story into numbered parts of <= 15:00, each with its own dedicated folder, opening and ending."
        )
    total = full_total
    if preview: total = min(total, preview); audio = audio[: int(total * SR)]
    nframes = int(math.ceil(total * FPS))
    wav = build / f"{v.name}_narration.wav"; write_wav(wav, audio)
    lufs = -14 if v.vertical else -16
    norm = build / f"{v.name}_narration_norm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", f"loudnorm=I={lufs}:TP=-1.0:LRA=11", "-ar", str(SR), str(norm)], check=True)
    jobs = max(1, min(jobs, nframes // (FPS * 5) or 1))
    bounds = [nframes * i // jobs for i in range(jobs + 1)]
    segs = [(str(script_path), v.name, voice, bounds[i], bounds[i + 1], str(build / f"{v.name}_seg{i:02d}.mp4")) for i in range(jobs)]
    print(f"[{v.name}] {total:.1f}s, {nframes} frames, {jobs} job(s)")
    if jobs == 1: _render_segment(segs[0])
    else:
        from multiprocessing import Pool
        with Pool(jobs) as pool: pool.map(_render_segment, segs)
    lst = build / f"{v.name}_segs.txt"; lst.write_text("".join(f"file '{Path(s[5]).name}'\n" for s in segs))
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(norm),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest",   # 48 kHz stereo: what YouTube and every player expect
                    "-movflags", "+faststart", str(out_mp4)], check=True)
    for s in segs: Path(s[5]).unlink(missing_ok=True)
    srt = out_mp4.with_suffix(".en.srt")
    srt.write_text("".join(f"{i}\n{fmt_ts(a)} --> {fmt_ts(b)}\n{txt}\n\n" for i, (a, b, txt) in enumerate(cues, 1) if a < total), encoding="utf-8")
    meta = {"duration_s": round(total, 2), "voice": voice,
            "chapters": [], "glossary": [{"t": fmt_ts(t, False), "term": term, "definition": d_} for t, term, d_ in terms],
            "scenes": [{"t": round(s[0], 2), "dur": round(s[1], 2), "kind": sc.kind, "chapter": sc.chapter, "title": sc.title} for sc, s in zip(scenes, spans)]}
    seen = set()
    for sc, s in zip(scenes, spans):
        if sc.lines and sc.chapter not in seen:
            seen.add(sc.chapter); meta["chapters"].append({"t": fmt_ts(0 if not meta["chapters"] else s[0], False), "title": v.chapters[sc.chapter]})
    (build / f"{v.name}_timeline.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    if v.name == "main":
        (build / "chapters.json").write_text(json.dumps(meta["chapters"], indent=1), encoding="utf-8")
        (build / "glossary.json").write_text(json.dumps(meta["glossary"], indent=1), encoding="utf-8")
    print(f"[{v.name}] -> {out_mp4}  ({total:.1f}s)")

def render_thumbs(mod, topic: Path, slug: str):
    (topic / "thumbnails").mkdir(parents=True, exist_ok=True)
    for letter, kw in zip("ABC", getattr(mod, "THUMBS", [])):
        big = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(big); d = Draw(c)
        background(c); title_card(d, **kw); d.text("Infernetes", W - 60, H - 40, 26, WHITE, 0.35, F_UI, True, 'r')
        small = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720); c2 = cairo.Context(small)
        c2.scale(1280 / W, 720 / H); c2.set_source_surface(big); c2.get_source().set_filter(cairo.FILTER_BEST); c2.paint()
        out = topic / "thumbnails" / f"thumbnail_{letter}_{slug}.png"; small.write_to_png(str(out))
        print(f"thumbnail {letter} -> {out} ({out.stat().st_size // 1024} KB)")

def stills(script_path, mod, voice, times):
    src = script_path.parent; v = mod.MAIN
    scenes, spans, cues, _, terms = build_timeline(mod, v, src, voice)
    fn = frame_fn(v, scenes, spans, cues, terms); w, h = v.size
    outdir = src / "build" / "stills"; outdir.mkdir(parents=True, exist_ok=True)
    for T in times:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); fn(float(T), s)
        p = outdir / f"main_{float(T):07.2f}.png"; s.write_to_png(str(p)); print(p)


# ============================================================================ CLI
def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script"); ap.add_argument("cmd", choices=["tts", "clone", "convert", "voiceover", "render", "all", "frames"])
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--voice", choices=["kokoro", "cloned", "cloned-tts"], default="kokoro")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--only", choices=["main", "shorts", "thumbs"])
    ap.add_argument("--preview", type=float, default=0, help="render only the first N seconds of each video")
    a = ap.parse_args()
    script = Path(a.script).resolve(); src = script.parent; topic = src.parent
    mod = load_script(script); slug = mod.MAIN.slug
    output_root = (Path.cwd() / "outputs" / "inferenetes-videos").resolve()
    if topic.parent != output_root:
        raise SystemExit(
            f"Infernetes output folder must be outputs/inferenetes-videos/<topic-slug>/; "
            f"got {topic}"
        )
    if topic.name != slug:
        raise SystemExit(f"Folder {topic.name!r} must match MAIN.slug {slug!r}")
    if a.cmd == "voiceover": return write_voiceover(mod, src)
    if a.cmd in ("clone", "convert"): return convert_cmd(mod, src)
    if a.cmd in ("tts",) or (a.cmd == "all" and a.voice in ("kokoro", "cloned")): tts(mod, src)
    if a.cmd == "tts": return
    if a.cmd in ("render", "all") and a.voice == "cloned" and a.only != "thumbs": wait_for_cloned(mod, src)
    if a.cmd == "frames": return stills(script, mod, a.voice, a.times)
    if a.only in (None, "thumbs"): render_thumbs(mod, topic, slug)
    if a.only in (None, "main"): render_video(script, mod, mod.MAIN, a.voice, a.jobs, topic / f"{slug}.mp4", a.preview)
    if a.only in (None, "shorts"):
        for s in getattr(mod, "SHORTS", []):
            render_video(script, mod, s, a.voice, a.jobs, topic / "shorts" / f"{s.name}_{s.slug}.mp4", a.preview)

if __name__ == "__main__":
    main()
