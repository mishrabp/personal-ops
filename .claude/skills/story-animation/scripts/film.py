#!/usr/bin/env python3
"""story-animation helper: $0 feature-quality 3D animation (image and video generation) on free Hugging Face ZeroGPU Spaces, a GPU-time
guard, QC frames and final assembly.

$0 GUARANTEE (enforced here, not by instructions):
  1. Only free Hugging Face ZeroGPU Spaces are ever called (gradio_client + HF_TOKEN). Every endpoint must have
     "provider": "hf_space"; anything else is refused. There is no paid-API code in this script.
  2. No ZeroGPU overage: Hugging Face only bills GPU time past the free quota when credits are added. This script
     keeps an account-wide rolling-24 h ledger (outputs/.zerogpu_ledger.jsonl, shared with story-film) of quota used = wall time
     (over-counts: includes queue time) x the Space's size multiplier (xlarge = 2), and refuses to start a call
     whose reservation (the Space's requested duration x multiplier) does not fit under HARD_CAP_MINUTES. It also
     stops at the Space's own quota error. Either way: exit 4, resume later.

Run from the project root. Every path is relative to it. Spaces, argument templates and limits live in
../config/models.json.

Commands:
  doctor                         check HF_TOKEN, gradio_client, ffmpeg and the account's billing status
  init --slug S --brief TEXT [--aspect 16:9|9:16] [--seconds 60] [--style TEXT]
                                 create outputs/story-animation/<slug>/ with project.json and the folder layout
  image --project DIR --out PNG (--prompt TEXT | --prompt-file F) [--ref IMG ...] [--aspect A] [--force]
                                 one still: text-to-image, or the multi-reference edit model when --ref is given
  video --project DIR --image PNG --out MP4 (--prompt TEXT | --prompt-file F) [--kind dialogue|action|silent]
        [--seconds N] [--force]
                                 one shot: image-to-video from a keyframe
  batch --project DIR --jobs JOBS.json [--parallel 2] [--force]
                                 many image/video jobs (see "Jobs file"); skips finished outputs
  estimate --project DIR [--screenplay FILE]
                                 GPU-minutes and days of quota needed to shoot a screenplay
  quota                          GPU minutes used in the last 24 h vs the hard cap, and when room frees up
  ledger --project DIR           this project's calls and GPU time
  limits --project DIR           per shot kind: model, allowed seconds, audio yes/no; edit model's max refs
  frames --video MP4 --out DIR [--n 4]
                                 QC: N evenly spaced frames as PNG + duration, resolution, audio presence (JSON)
  assemble --project DIR --edl EDL.json [--music FILE]
                                 cut the final film: conform clips, concat, fades, loudness, .srt and poster
  space-api --space OWNER/NAME   print a Space's API (to fix a template in config/models.json)

Jobs file (JSON list):
  {"id": "kf_s01_sh01", "type": "image", "prompt": "...", "refs": ["a.png", "b.png"], "aspect": "16:9", "out": "..."}
  {"id": "s01_sh01", "type": "video", "image": "kf.png", "prompt": "...", "kind": "dialogue|action|silent",
   "seconds": 5, "out": "..."}
  "prompt_file" may replace "prompt"; "extra": {...} is merged into the Space arguments last.

Exit codes: 0 ok, 1 error, 2 setup missing, 4 free GPU quota used up for now (re-run later).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PROJECT_ROOT = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
CONFIG = os.path.join(SKILL, "config", "models.json")
OUT_ROOT = os.path.join("outputs", "story-animation")
GPU_LEDGER = os.path.join("outputs", ".zerogpu_ledger.jsonl")   # shared by every skill on this HF account
HARD_CAP_MINUTES = 36          # below the PRO plan's ~40 free GPU-min/day; config may lower it, never raise it
WINDOW_S = 24 * 3600
VIDEO_ROLE = {"dialogue": "video_dialogue", "action": "video_action", "silent": "video_silent"}
_lock = threading.Lock()
_reserved = {"s": 0.0}         # GPU seconds reserved by calls in flight


# ------------------------------------------------------------------ basics
def die(msg, code=1):
    print(json.dumps({"ok": False, "error": msg}), flush=True)
    sys.exit(code)


def say(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def config():
    cfg = load_json(CONFIG)
    for ep_id, ep in cfg["endpoints"].items():       # $0 guard 1: only free Spaces may be configured
        if ep.get("provider") != "hf_space" or not ep.get("space"):
            die(f"refused: endpoint {ep_id} is not a free Hugging Face Space. This skill only generates $0 video.")
    return cfg


def cap_seconds(cfg):
    return 60 * min(HARD_CAP_MINUTES, float(cfg.get("daily_cap_minutes", HARD_CAP_MINUTES)))


def hf_token():
    """HF_TOKEN from the environment, else the HF_TOKEN line of the project's .env (no other value is read)."""
    tok = os.environ.get("HF_TOKEN")
    if tok:
        return tok
    env = os.path.join(PROJECT_ROOT, ".env")
    if os.path.exists(env):
        with open(env, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("HF_TOKEN="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def need_setup():
    if not hf_token():
        die("HF_TOKEN missing: add HF_TOKEN=<token> to .env (huggingface.co > Settings > Access Tokens)", 2)
    try:
        import gradio_client  # noqa: F401
    except ImportError:
        die("missing package gradio_client: run ./claude.sh from the project root", 2)


def project(dir_):
    p = load_json(os.path.join(dir_, "project.json"))
    if p is None:
        die(f"{dir_}/project.json not found: run init first", 2)
    return p


def chain(cfg, role):
    return cfg["roles"][role]


def job_chain(cfg, job):
    if job["type"] == "image":
        return chain(cfg, "edit" if job.get("refs") else "image")
    return chain(cfg, VIDEO_ROLE.get(job.get("kind", "action"), "video_action"))


def snap_seconds(ep, seconds):
    lo, hi, step = ep.get("seconds_range", [1, 10, 0.5])
    return round(min(hi, max(lo, round(float(seconds) / step) * step)), 2)


def gpu_est(ep, seconds=None):
    """Expected quota use of one call (already includes the size multiplier)."""
    g = ep.get("gpu_s", {})
    return g.get("per_call", 0) + g.get("per_second", 0) * (seconds or 0)


def admission(ep, seconds=None):
    """Quota that must be free before the Space admits the call: its requested duration x size multiplier."""
    return max(ep.get("reserve_s", 0), gpu_est(ep, seconds))


# ------------------------------------------------------------------ GPU-time guard ($0 guard 2)
class QuotaError(Exception):
    """Free GPU time used up (local cap or the Space's quota): stop the batch, resume later."""


def gpu_rows():
    rows = []
    if os.path.exists(GPU_LEDGER):
        with open(GPU_LEDGER, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    return rows


def gpu_used_24h():
    cutoff = time.time() - WINDOW_S
    return sum(r["gpu_wall_s"] for r in gpu_rows() if r["t"] >= cutoff)


def reserve(cfg, est, need):
    """Hold est seconds for a call in flight; refuse when the admission reservation `need` does not fit the cap."""
    with _lock:
        used = gpu_used_24h() + _reserved["s"]
        if used + need > cap_seconds(cfg):
            raise QuotaError(f"local $0 guard: {used / 60:.1f} GPU-min used in the last 24 h; this call reserves "
                             f"{need / 60:.1f} min, which would pass the {cap_seconds(cfg) / 60:.0f}-min cap")
        _reserved["s"] += est


def release(est, actual, job_id, ep_id, dir_):
    with _lock:
        _reserved["s"] -= est
        if actual is not None:
            os.makedirs(OUT_ROOT, exist_ok=True)
            with open(GPU_LEDGER, "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": time.time(), "time": now(), "gpu_wall_s": actual, "job": job_id,
                                    "endpoint": ep_id, "project": dir_}) + "\n")


# ------------------------------------------------------------------ Hugging Face Spaces
_clients = {}


def space_client(space):
    from gradio_client import Client
    with _lock:
        if space not in _clients:
            try:
                _clients[space] = Client(space, token=hf_token(), verbose=False)
            except TypeError:   # older gradio_client
                _clients[space] = Client(space, hf_token=hf_token(), verbose=False)
        return _clients[space]


def fill(template, ctx):
    """Replace "{name}" placeholders (whole-string values only) in a JSON-like template with ctx values."""
    if isinstance(template, str) and template.startswith("{") and template.endswith("}") and template[1:-1] in ctx:
        return ctx[template[1:-1]]
    if isinstance(template, dict):
        return {k: fill(v, ctx) for k, v in template.items()}
    if isinstance(template, list):
        return [fill(v, ctx) for v in template]
    return template


def find_paths(obj):
    """Local file paths in a gradio_client result (str path, {"video": ..}, {"image": ..}, {"path": ..}, galleries)."""
    if isinstance(obj, str):
        return [obj] if os.path.isfile(obj) else []
    if isinstance(obj, dict):
        for k in ("video", "image", "path", "name"):
            if obj.get(k):
                found = find_paths(obj[k])
                if found:
                    return found
        return []
    if isinstance(obj, (list, tuple)):
        out = []
        for v in obj:
            out += find_paths(v)
        return out
    return []


def store(src, out):
    """Copy a Space's output to out, converting the container when the extension differs (webp->png, webm->mp4)."""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if os.path.splitext(src)[1].lower() == os.path.splitext(out)[1].lower():
        shutil.copyfile(src, out)
    else:
        extra = ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac"] if out.endswith(".mp4") else []
        ff(["-i", src] + extra + [out])


def run_space(ep, job, seconds):
    """One Space call. Returns (paths, info). Raises QuotaError on an exhausted ZeroGPU quota."""
    from gradio_client import handle_file
    refs = job.get("refs") or ([job["image"]] if job.get("image") else [])
    aspect = job.get("aspect") or "16:9"
    size = ep.get("size_map", {}).get(aspect, {})
    ctx = {"prompt": job["prompt"], "seconds": seconds,
           "negative": job.get("negative_prompt") or ep.get("default_negative", ""),
           "aspect": ep.get("aspect_map", {}).get(aspect, aspect),
           "width": size.get("width"), "height": size.get("height"),
           "image": handle_file(refs[0]) if refs else None,
           "images": [{"image": handle_file(r), "caption": None} for r in refs]}
    kwargs = fill(ep["inputs"], ctx)
    kwargs.update(job.get("extra") or {})
    start = time.time()
    try:
        result = space_client(ep["space"]).predict(api_name=ep["api_name"], **kwargs)
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if "quota" in msg.lower():
            raise QuotaError(msg) from e
        raise RuntimeError(f"{ep['id']}: {msg[:1200]}") from e
    elapsed = round(time.time() - start, 1)
    picked = result[ep["output"]] if isinstance(result, (list, tuple)) and "output" in ep else result
    paths = find_paths(picked)
    if not paths:
        raise RuntimeError(f"{ep['id']}: no file in result: {str(result)[:600]}", elapsed)
    loggable = {k: (v if not isinstance(v, (dict, list)) else "<files>") for k, v in kwargs.items()}
    return paths, {"elapsed_s": elapsed, "arguments": loggable}


def log_call(dir_, row):
    with _lock, open(os.path.join(dir_, "ledger.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def job_prompt(job):
    if job.get("prompt_file"):
        with open(job["prompt_file"], encoding="utf-8") as f:
            job["prompt"] = f.read().strip()
    if not job.get("prompt"):
        raise ValueError(f"job {job.get('id')}: no prompt")
    return job


def run_job(dir_, cfg, job, force=False):
    """Try each Space in the job's chain. QuotaError propagates (the batch stops); other errors fall back."""
    out = job["out"]
    if os.path.exists(out) and not force:
        return {"id": job["id"], "ok": True, "skipped": "exists", "out": out}
    try:
        job_prompt(job)
        for r in (job.get("refs") or []) + [job.get("image")]:
            if r and not os.path.exists(r):
                raise FileNotFoundError(f"input image not found: {r}")
    except Exception as e:  # noqa: BLE001
        return {"id": job["id"], "ok": False, "error": str(e)}
    errors = []
    for ep_id in job_chain(cfg, job):
        ep = dict(cfg["endpoints"][ep_id], id=ep_id)
        if job.get("refs") and len(job["refs"]) > ep.get("max_refs", 99):
            errors.append(f"{ep_id}: takes at most {ep['max_refs']} reference image(s)")
            continue
        seconds = snap_seconds(ep, job.get("seconds", 5)) if job["type"] == "video" else None
        est = gpu_est(ep, seconds)
        mult = ep.get("quota_multiplier", 1)
        reserve(cfg, est, admission(ep, seconds))   # raises QuotaError before any call that could pass the cap
        actual = None
        try:
            paths, info = run_space(ep, job, seconds)
            actual = round(info["elapsed_s"] * mult, 1)
        except QuotaError:
            release(est, None, job["id"], ep_id, dir_)
            raise
        except Exception as e:  # noqa: BLE001
            spent_s = e.args[1] * mult if isinstance(e, RuntimeError) and len(e.args) > 1 else est
            release(est, spent_s, job["id"], ep_id, dir_)   # failed calls may still have used GPU: count them
            errors.append(str(e.args[0] if e.args else e))
            continue
        release(est, actual, job["id"], ep_id, dir_)
        store(paths[0], out)
        log_call(dir_, {"time": now(), "job": job["id"], "endpoint": ep_id, "gpu_wall_s": actual, "out": out})
        save_json(os.path.splitext(out)[0] + ".json", {"job": job["id"], "endpoint": ep_id, "space": ep["space"],
                                                       "seconds": seconds, "created": now(), **info})
        return {"id": job["id"], "ok": True, "endpoint": ep_id, "out": out, "seconds": seconds,
                "elapsed_s": actual, "fallback_errors": errors or None}
    return {"id": job["id"], "ok": False, "error": " | ".join(errors) or "all Spaces failed"}


def run_jobs(dir_, jobs, parallel, force):
    need_setup()
    cfg = config()
    project(dir_)
    for j in jobs:
        if j.get("type") not in ("image", "video") or not j.get("out") or not j.get("id"):
            die(f"bad job (needs id, type image|video, out): {json.dumps(j)[:300]}")
    todo = [j for j in jobs if force or not os.path.exists(j["out"])]
    est = sum(gpu_est(cfg["endpoints"][job_chain(cfg, j)[0]], j.get("seconds", 5)) for j in todo)
    used = gpu_used_24h()
    say({"batch": len(jobs), "to_run": len(todo), "est_gpu_minutes": round(est / 60, 1),
         "used_24h_minutes": round(used / 60, 1), "cap_minutes": cap_seconds(cfg) / 60, "cost_usd": 0})
    results, stop = [], threading.Event()

    def guarded(j):
        if stop.is_set():
            return {"id": j["id"], "ok": False, "deferred": "quota"}
        try:
            return run_job(dir_, cfg, j, force)
        except QuotaError as e:
            stop.set()
            return {"id": j["id"], "ok": False, "deferred": "quota", "error": str(e)[:400]}

    with cf.ThreadPoolExecutor(max_workers=max(1, min(parallel, 2))) as pool:
        for fut in cf.as_completed([pool.submit(guarded, j) for j in jobs]):
            res = fut.result()
            results.append(res)
            say(res)
    ok = sum(1 for r in results if r["ok"])
    deferred = sum(1 for r in results if r.get("deferred"))
    say({"done": True, "ok": ok, "failed": len(results) - ok - deferred, "deferred_quota": deferred,
         "used_24h_minutes": round(gpu_used_24h() / 60, 1), "cost_usd": 0})
    if deferred:
        say({"quota": "Free GPU time used up for now. Re-run the same command later (`film.py quota` says when); "
                      "finished outputs are skipped."})
        return 4
    return 0 if ok == len(results) else 1


# ------------------------------------------------------------------ ffmpeg helpers
def ffprobe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:"
                        "format=duration", "-of", "json", path], capture_output=True, text=True)
    if r.returncode:
        die(f"ffprobe failed on {path}: {r.stderr.strip()[:400]}")
    info = json.loads(r.stdout)
    v = next((s for s in info.get("streams", []) if s["codec_type"] == "video"), {})
    return {"duration": round(float(info.get("format", {}).get("duration", 0)), 3), "width": v.get("width"),
            "height": v.get("height"), "fps": v.get("r_frame_rate"),
            "has_audio": any(s["codec_type"] == "audio" for s in info.get("streams", []))}


def ff(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args, capture_output=True, text=True)
    if r.returncode:
        die(f"ffmpeg failed: {r.stderr.strip()[-1500:]}")


def frame_size(aspect):
    return (1080, 1920) if aspect == "9:16" else (1920, 1080)


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


# ------------------------------------------------------------------ commands
def cmd_doctor(_):
    cfg = config()
    missing = [f"{t} (run ./claude.sh)" for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
    if not hf_token():
        missing.append("HF_TOKEN in .env")
    try:
        import gradio_client  # noqa: F401
    except ImportError:
        missing.append("gradio_client package (run ./claude.sh)")
    account = {}
    if hf_token():
        try:
            req = urllib.request.Request("https://huggingface.co/api/whoami-v2",
                                         headers={"Authorization": f"Bearer {hf_token()}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                me = json.loads(r.read())
            account = {"user": me.get("name"), "pro": me.get("isPro"), "payment_method": me.get("canPay")}
        except Exception as e:  # noqa: BLE001
            account = {"error": f"whoami failed: {e}"}
    notes = []
    if account.get("pro") is False:
        notes.append("Free (non-PRO) account: only a few GPU-minutes a day. Set daily_cap_minutes in config to ~4.")
    if account.get("payment_method"):
        notes.append("The account has a payment method, so ZeroGPU overage could be billed. The local cap "
                     f"({cap_seconds(cfg) / 60:.0f} min / 24 h) is what keeps this at $0: never raise it.")
    say({"ok": not missing, "missing": missing or None, "account": account, "cost_usd": 0,
         "cap_minutes": cap_seconds(cfg) / 60, "used_24h_minutes": round(gpu_used_24h() / 60, 1),
         "notes": notes or None})
    return 0 if not missing else 2


def cmd_init(a):
    slug = "".join(c if c.isalnum() or c == "-" else "-" for c in a.slug.lower()).strip("-")
    dir_ = os.path.join(OUT_ROOT, slug)
    if os.path.exists(os.path.join(dir_, "project.json")):
        say({"ok": True, "exists": True, "project": dir_, **project(dir_)})
        return 0
    for sub in ("story/characters", "screenplay/backdrops", "shoot/keyframes", "shoot/clips", "shoot/qc", "final"):
        os.makedirs(os.path.join(dir_, sub), exist_ok=True)
    proj = {"slug": slug, "brief": a.brief, "aspect": a.aspect, "target_seconds": a.seconds, "cost": "$0 only",
            "style": a.style, "created": now(), "stage": "story"}
    save_json(os.path.join(dir_, "project.json"), proj)
    say({"ok": True, "project": dir_, **proj})
    return 0


def cmd_image(a):
    job = {"id": os.path.splitext(os.path.basename(a.out))[0], "type": "image", "prompt": a.prompt,
           "prompt_file": a.prompt_file, "refs": a.ref or [], "aspect": a.aspect, "out": a.out}
    return run_jobs(a.project, [job], 1, a.force)


def cmd_video(a):
    job = {"id": os.path.splitext(os.path.basename(a.out))[0], "type": "video", "prompt": a.prompt,
           "prompt_file": a.prompt_file, "image": a.image, "kind": a.kind, "seconds": a.seconds,
           "aspect": project(a.project).get("aspect"), "out": a.out}
    return run_jobs(a.project, [job], 1, a.force)


def cmd_batch(a):
    jobs = load_json(a.jobs)
    if not isinstance(jobs, list):
        die(f"{a.jobs}: expected a JSON list of jobs")
    aspect = project(a.project).get("aspect")
    for j in jobs:
        if j.get("type") == "video":
            j.setdefault("aspect", aspect)
    return run_jobs(a.project, jobs, a.parallel, a.force)


def cmd_estimate(a):
    cfg = config()
    sp = load_json(a.screenplay or os.path.join(a.project, "screenplay", "screenplay.json"))
    if not sp:
        die("screenplay not found")
    shots = [s for sc in sp.get("scenes", []) for s in sc.get("shots", [])]
    kf_ep = cfg["endpoints"][chain(cfg, "edit")[0]]
    rows, total_s, gpu = [], 0.0, 0.0
    for s in shots:
        ep_id = chain(cfg, VIDEO_ROLE.get(s.get("kind", "action"), "video_action"))[0]
        ep = cfg["endpoints"][ep_id]
        secs = snap_seconds(ep, s.get("duration", 5))
        g = gpu_est(ep, secs) + gpu_est(kf_ep) * (2 if s.get("end_keyframe_prompt") else 1)
        gpu += g
        total_s += secs
        rows.append({"shot": s.get("id"), "model": ep_id, "seconds": secs, "gpu_min": round(g / 60, 1)})
    allowance = cfg.get("retake_allowance", 0.35)
    gpu_min = gpu * (1 + allowance) / 60
    cap = cap_seconds(cfg) / 60
    say({"shots": len(shots), "screen_seconds": total_s, "cost_usd": 0, "est_gpu_minutes": round(gpu_min, 1),
         "retake_allowance": allowance, "cap_minutes_per_24h": cap, "est_days": max(1, -(-int(gpu_min) // int(cap))),
         "per_shot": rows, "note": "rough estimates; the batch stops at the cap and resumes later"})
    return 0


def cmd_quota(_):
    cfg = config()
    cutoff = time.time() - WINDOW_S
    recent = sorted((r for r in gpu_rows() if r["t"] >= cutoff), key=lambda r: r["t"])
    used = sum(r["gpu_wall_s"] for r in recent)
    cap = cap_seconds(cfg)
    free_at, acc = None, used
    for r in recent:                       # when enough old calls age out to free 10 minutes
        if cap - acc >= 600:
            break
        acc -= r["gpu_wall_s"]
        free_at = dt.datetime.fromtimestamp(r["t"] + WINDOW_S).isoformat(timespec="minutes")
    say({"used_24h_minutes": round(used / 60, 1), "cap_minutes": cap / 60, "left_minutes": round((cap - used) / 60, 1),
         "10_min_free_at": free_at if cap - used < 600 else "now", "cost_usd": 0})
    return 0


def cmd_ledger(a):
    project(a.project)
    rows = []
    path = os.path.join(a.project, "ledger.jsonl")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    by_ep = {}
    for r in rows:
        by_ep[r["endpoint"]] = by_ep.get(r["endpoint"], 0) + 1
    say({"calls": len(rows), "gpu_wall_minutes": round(sum(r.get("gpu_wall_s", 0) for r in rows) / 60, 1),
         "calls_by_model": by_ep, "cost_usd": 0})
    return 0


def cmd_limits(a):
    cfg = config()
    project(a.project)
    out = {}
    for kind, role in VIDEO_ROLE.items():
        ep_id = chain(cfg, role)[0]
        ep = cfg["endpoints"][ep_id]
        rng = ep.get("seconds_range", [1, 10, 0.5])
        out[kind] = {"model": ep_id, "seconds": f"{rng[0]}-{rng[1]}", "audio": ep.get("audio", False),
                     "speech": ep.get("speech", "none"), "why": ep.get("why")}
    img = {r: chain(cfg, r)[0] for r in ("image", "edit")}
    say({"shot_kinds": out, "images": img, "max_refs": cfg["endpoints"][img["edit"]].get("max_refs"),
         "notes": cfg.get("notes")})
    return 0


def cmd_frames(a):
    info = ffprobe(a.video)
    os.makedirs(a.out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.video))[0]
    dur, frames = info["duration"], []
    for i in range(a.n):
        t = dur * (i + 0.5) / a.n
        path = os.path.join(a.out, f"{stem}_f{i + 1}.png")
        ff(["-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", "-vf", "scale=960:-2", path])
        frames.append({"t": round(t, 2), "file": path})
    say({"video": a.video, **info, "frames": frames})
    return 0


def cmd_assemble(a):
    proj = project(a.project)
    edl = load_json(a.edl)
    if not edl or not edl.get("clips"):
        die(f"{a.edl}: needs a non-empty 'clips' list")
    W, H = frame_size(proj.get("aspect"))
    fps = edl.get("fps", 24)
    work = os.path.join(a.project, "final", ".work")
    os.makedirs(work, exist_ok=True)
    parts, cues, t = [], [], 0.0
    for i, c in enumerate(edl["clips"]):
        if not os.path.exists(c["file"]):
            die(f"clip missing: {c['file']}")
        info = ffprobe(c["file"])
        cin = float(c.get("in", 0))
        cout = min(float(c.get("out", info["duration"])), info["duration"])
        length = max(0.1, cout - cin)
        gain = float(c.get("audio_gain_db", 0))
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,"
              f"setsar=1,fps={fps},format=yuv420p")
        part = os.path.join(work, f"{i:03d}.mp4")
        inputs = ["-ss", f"{cin:.3f}", "-t", f"{length:.3f}", "-i", c["file"]]
        if info["has_audio"]:
            amap = ["-map", "0:v:0", "-map", "0:a:0", "-af", f"aresample=48000,volume={gain}dB"]
        else:
            inputs += ["-f", "lavfi", "-t", f"{length:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            amap = ["-map", "0:v:0", "-map", "1:a:0"]
        ff(inputs + amap + ["-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-c:a", "aac",
                            "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", part])
        lines = c.get("dialogue") or []
        for k, ln in enumerate(lines):
            seg = length / len(lines)
            text = f"{ln.get('character', '').upper()}: {ln['line']}" if edl.get("srt_names") else ln["line"]
            cues.append((t + k * seg + 0.1, t + (k + 1) * seg - 0.1, text))
        parts.append(part)
        t += ffprobe(part)["duration"]
    listing = os.path.join(work, "concat.txt")
    with open(listing, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    joined = os.path.join(work, "joined.mp4")
    ff(["-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", joined])
    total = ffprobe(joined)["duration"]
    fi, fo = float(edl.get("fade_in", 0.5)), float(edl.get("fade_out", 1.0))
    vf = f"fade=t=in:st=0:d={fi},fade=t=out:st={max(0, total - fo):.3f}:d={fo}"
    afade = f"afade=t=in:st=0:d={fi},afade=t=out:st={max(0, total - fo):.3f}:d={fo}"
    out = os.path.join(a.project, "final", f"{proj['slug']}.mp4")
    music = a.music or edl.get("music")
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", out]
    if music:
        mdb = float(edl.get("music_gain_db", -18))
        fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{total:.3f},volume={mdb}dB[m];"
              f"[0:a][m]amix=inputs=2:duration=first:normalize=0,{afade},loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        ff(["-i", joined, "-i", music, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-vf", vf] + enc)
    else:
        ff(["-i", joined, "-vf", vf, "-af", f"{afade},loudnorm=I=-14:TP=-1.5:LRA=11"] + enc)
    srt = None
    if cues:
        srt = os.path.splitext(out)[0] + ".srt"
        with open(srt, "w", encoding="utf-8") as f:
            for n, (s, e, text) in enumerate(cues, 1):
                f.write(f"{n}\n{srt_time(s)} --> {srt_time(e)}\n{text}\n\n")
    poster = os.path.join(a.project, "final", "poster.png")
    ff(["-ss", f"{float(edl.get('poster_at', total / 3)):.3f}", "-i", out, "-frames:v", "1", poster])
    shutil.rmtree(work, ignore_errors=True)
    say({"ok": True, "film": out, **ffprobe(out), "srt": srt, "poster": poster, "cost_usd": 0})
    return 0


def cmd_space_api(a):
    sub = a.space.replace("/", "-").replace(".", "-").replace("_", "-").lower()
    try:
        with urllib.request.urlopen(f"https://{sub}.hf.space/gradio_api/info", timeout=60) as r:
            info = json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        die(f"could not read the API of {a.space}: {e}")
    out = {}
    for name, ep in info.get("named_endpoints", {}).items():
        out[name] = {"inputs": [{"name": p.get("parameter_name"), "component": p.get("component"),
                                 "default": p.get("parameter_default")} for p in ep["parameters"]],
                     "returns": [r.get("component") for r in ep["returns"]]}
    say({"space": a.space, "endpoints": out})
    return 0


def main():
    os.chdir(PROJECT_ROOT)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    sub.add_parser("quota")
    p = sub.add_parser("init")
    p.add_argument("--slug", required=True)
    p.add_argument("--brief", required=True)
    p.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    p.add_argument("--seconds", type=int, default=60)
    p.add_argument("--style", default="high-end 3D animated feature film")
    for name in ("image", "video"):
        p = sub.add_parser(name)
        p.add_argument("--project", required=True)
        p.add_argument("--out", required=True)
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("--prompt")
        g.add_argument("--prompt-file")
        p.add_argument("--force", action="store_true")
        if name == "image":
            p.add_argument("--ref", nargs="*")
            p.add_argument("--aspect", default="16:9")
        else:
            p.add_argument("--image", required=True)
            p.add_argument("--kind", default="action", choices=list(VIDEO_ROLE))
            p.add_argument("--seconds", type=float, default=5)
    p = sub.add_parser("batch")
    p.add_argument("--project", required=True)
    p.add_argument("--jobs", required=True)
    p.add_argument("--parallel", type=int, default=2)
    p.add_argument("--force", action="store_true")
    for name in ("estimate", "ledger", "limits"):
        p = sub.add_parser(name)
        p.add_argument("--project", required=True)
        if name == "estimate":
            p.add_argument("--screenplay")
    p = sub.add_parser("frames")
    p.add_argument("--video", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=4)
    p = sub.add_parser("assemble")
    p.add_argument("--project", required=True)
    p.add_argument("--edl", required=True)
    p.add_argument("--music")
    p = sub.add_parser("space-api")
    p.add_argument("--space", required=True)
    a = ap.parse_args()
    return globals()["cmd_" + a.cmd.replace("-", "_")](a) or 0


if __name__ == "__main__":
    sys.exit(main())
