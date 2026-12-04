#!/usr/bin/env python3
"""Make every caption line in Bibhu's voice with Chatterbox, from his reference WAV. Two modes, chosen per line by the engine:

  convert (default)  the line's male Kokoro WAV ("source") -> ChatterboxVC voice conversion. Keeps Kokoro's timing.
  speak              the line's text -> ChatterboxTTS, spoken directly in his voice (no Kokoro involved).

Runs in the Chatterbox env (contexts/voice/.venv), started automatically by `engine.py ... tts` (or `... clone`):

    python clone_worker.py <topic>/src/audio/cloned --ref <reference.wav> [--workers N]

The engine writes <cloned>/lines.json first: [{"file": "<key>.wav", "text": "<spoken text>", "source": "<kokoro wav>"
(convert mode only)}, ...] in script order. For every entry without <cloned>/<key>.wav, a worker makes the line (speak
settings from voice_settings.json next to this file), trims leading/trailing silence and writes the WAV atomically
(.part, then rename). Workers exit if their parent dies. The engine times captions from these files exactly as it does for Kokoro lines.

Parallelism: N worker processes (default one per 2 CPU cores, at most 4; or $INFERNETES_VC_WORKERS), each with its own
model and an equal share of the CPU threads. A worker claims a line by creating <key>.wav.claim exclusively, so no line
is synthesised twice. One worker set per topic: a lock file holds the parent's PID. Exits when every line exists.

Outputs carry Resemble AI's inaudible Perth watermark, as Chatterbox always applies it.
"""
import argparse, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from synthesize import SETTINGS, load_json, chunks  # noqa: E402

LOCK = ".clone.lock"
CLAIM = ".claim"


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0); return True
    except (OSError, ValueError):
        return False


def jobs(dst: Path):
    return json.loads((dst / "lines.json").read_text(encoding="utf-8"))


def pending(dst: Path):
    return [j for j in jobs(dst) if not (dst / j["file"]).exists() and not (dst / (j["file"] + CLAIM)).exists()]


def claim(dst: Path, name: str) -> bool:
    try:
        os.close(os.open(dst / (name + CLAIM), os.O_CREAT | os.O_EXCL | os.O_WRONLY)); return True
    except FileExistsError:
        return False


def trim(wav, sr, thresh=0.01, pad=0.05):
    """drop leading/trailing silence, keep `pad` seconds each side (the engine adds its own gaps)"""
    idx = (wav.abs().amax(dim=0) > thresh).nonzero().flatten()
    if idx.numel() == 0: return wav
    p = int(pad * sr)
    return wav[..., max(0, int(idx[0]) - p): min(wav.shape[-1], int(idx[-1]) + p)]


def worker(idx: int, threads: int, dst: Path, ref: Path, parent: int):
    import torch, torchaudio as ta
    torch.set_num_threads(threads); torch.set_num_interop_threads(1)
    cfg = load_json("voice_settings.json", SETTINGS)
    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    models = {}

    def model(kind):
        if kind not in models:
            t = time.time()
            if kind == "convert":
                from chatterbox.vc import ChatterboxVC
                m = ChatterboxVC.from_pretrained(device); m.set_target_voice(str(ref))
            else:
                from chatterbox.tts import ChatterboxTTS
                m = ChatterboxTTS.from_pretrained(device=device)
                m.prepare_conditionals(str(ref), exaggeration=cfg["exaggeration"])
            models[kind] = m
            print(f"[w{idx}] {kind}: device={device} threads={threads} model loaded in {time.time() - t:.1f}s", flush=True)
        return models[kind]

    def speak(text):
        m = model("speak"); gap = torch.zeros(1, int(m.sr * cfg["sentence_gap_s"])); parts = []
        for c in chunks(text, cfg["max_chars"]):
            torch.manual_seed(cfg["seed"])
            w = m.generate(c, exaggeration=cfg["exaggeration"], cfg_weight=cfg["cfg_weight"], temperature=cfg["temperature"]).cpu()
            parts += [trim(w, m.sr), gap]
        return torch.cat(parts[:-1], dim=1), m.sr

    def convert(source):
        m = model("convert"); torch.manual_seed(cfg["seed"])
        return trim(m.generate(source).cpu(), m.sr), m.sr

    done = 0
    while True:
        if parent and os.getppid() != parent: print(f"[w{idx}] parent gone; exiting", flush=True); return
        todo = pending(dst)
        if not todo:
            print(f"[w{idx}] finished ({done} lines)", flush=True); return
        j = next((q for q in todo if claim(dst, q["file"])), None)
        if j is None: time.sleep(1); continue
        try:
            t = time.time()
            wav, sr = convert(j["source"]) if j.get("source") else speak(j["text"])
            tmp = dst / (j["file"] + ".part")
            ta.save(str(tmp), wav, sr, format="wav"); os.replace(tmp, dst / j["file"])
            done += 1
            print(f"[w{idx}] {j['file']}  {wav.shape[-1] / sr:4.1f}s audio in {time.time() - t:5.1f}s  "
                  f"({len(todo) - 1} queued)  {j['text'][:60]}", flush=True)
        finally:
            (dst / (j["file"] + CLAIM)).unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dst")
    ap.add_argument("--ref", required=True, help="reference WAV of Bibhu's voice")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("INFERNETES_VC_WORKERS", "0")),
                    help="parallel worker processes (0 = auto: one per 2 CPU cores, max 4)")
    a = ap.parse_args()
    dst, ref = Path(a.dst), Path(a.ref)
    if not ref.exists(): sys.exit(f"reference WAV not found: {ref}")
    if not (dst / "lines.json").exists(): sys.exit(f"no lines.json in {dst}: run engine.py ... tts")

    lock = dst / LOCK
    if lock.exists():
        try: other = int(lock.read_text().strip())
        except ValueError: other = -1
        if other != os.getpid() and alive(other):
            print(f"another voice worker (pid {other}) is already running for {dst}; exiting"); return
    lock.write_text(str(os.getpid()))
    for stale in dst.glob("*" + CLAIM): stale.unlink()   # left by a worker that was killed mid-line

    cores = os.cpu_count() or 2
    n = a.workers if a.workers > 0 else max(1, min(4, cores // 2))
    n = min(n, max(1, len(pending(dst))))
    threads = max(1, cores // n)
    print(f"voice worker pid {os.getpid()}: {n} worker(s) x {threads} thread(s), reference {ref.name}", flush=True)
    try:
        if n == 1:
            worker(0, threads, dst, ref, None)   # same process: no parent to watch
        else:
            import multiprocessing as mp
            ctx = mp.get_context("spawn")
            procs = [ctx.Process(target=worker, args=(i, threads, dst, ref, os.getpid())) for i in range(n)]
            import signal
            def stop(*_):
                for p in procs:
                    if p.is_alive(): p.terminate()
                sys.exit(1)
            signal.signal(signal.SIGTERM, stop)
            for p in procs: p.start()
            for p in procs: p.join()
        print(f"all lines ready -> {dst}", flush=True)
    finally:
        if lock.exists() and lock.read_text().strip() == str(os.getpid()): lock.unlink()


if __name__ == "__main__":
    main()
