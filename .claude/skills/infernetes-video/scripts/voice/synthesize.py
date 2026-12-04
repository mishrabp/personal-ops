#!/usr/bin/env python3
"""Narrate a script in Bibhu's cloned voice with Chatterbox (ResembleAI/chatterbox, MIT).

Input: a UTF-8 .txt file, one scene per paragraph (scenes separated by a blank line).
Output: <out_dir>/scene_001.wav, scene_002.wav, ... (one WAV per scene, 24 kHz mono)
        <out_dir>/narration_full.wav (all scenes joined, 0.6 s gap between scenes)

  python synthesize.py script.txt out_dir
  python synthesize.py --test               # one test sentence -> test_voice.wav

Settings live in voice_settings.json, pronunciations in pronunciations.json (both next to this file).
The reference clip is looked up in $INFERNETES_VOICE_DIR first, then next to this file. Keep reference WAVs out of git.
"""
import json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTINGS = {
    "reference_wav": "bibhu_voice_reference.wav",
    "exaggeration": 0.5,     # expressiveness; higher also speeds speech up
    "cfg_weight": 0.5,       # lower (~0.3) = slower, more deliberate pacing
    "temperature": 0.8,
    "seed": 42,              # fixed seed -> same voice character every run
    "max_chars": 280,        # long inputs drift; synthesize sentence groups up to this length
    "sentence_gap_s": 0.25,
    "scene_gap_s": 0.6,
}

def load_json(name, default):
    p = HERE / name
    return {**default, **json.loads(p.read_text(encoding="utf-8"))} if p.exists() else default

def apply_pronunciations(text, pron):
    for term, say in pron.items():
        text = re.sub(rf"(?<!\w){re.escape(term)}(?!\w)", say, text)
    return text

def chunks(paragraph, max_chars):
    sents = re.split(r"(?<=[.!?])\s+", paragraph.strip())
    out, cur = [], ""
    for s in sents:
        if cur and len(cur) + 1 + len(s) > max_chars:
            out.append(cur); cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur: out.append(cur)
    return out

def main():
    import torch, torchaudio as ta
    from chatterbox.tts import ChatterboxTTS

    cfg = load_json("voice_settings.json", SETTINGS)
    pron = load_json("pronunciations.json", {})
    vdir = Path(os.environ.get("INFERNETES_VOICE_DIR", HERE))
    ref = vdir / cfg["reference_wav"] if (vdir / cfg["reference_wav"]).exists() else HERE / cfg["reference_wav"]
    if not ref.exists():
        sys.exit(f"Reference clip not found: {ref}")

    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"device={device}  reference={ref.name}")
    model = ChatterboxTTS.from_pretrained(device=device)

    def say(text):
        torch.manual_seed(cfg["seed"])
        return model.generate(apply_pronunciations(text, pron), audio_prompt_path=str(ref),
                              exaggeration=cfg["exaggeration"], cfg_weight=cfg["cfg_weight"],
                              temperature=cfg["temperature"])

    if sys.argv[1:] == ["--test"]:
        t = time.time()
        wav = say("Welcome back to Infernetes. Today we'll make Kubernetes networking on AKS simple, step by step.")
        ta.save(str(HERE / "test_voice.wav"), wav, model.sr)
        dur = wav.shape[-1] / model.sr
        print(f"wrote test_voice.wav  audio={dur:.1f}s  took={time.time()-t:.1f}s  (x{(time.time()-t)/dur:.1f} real time)")
        return

    if len(sys.argv) != 3:
        sys.exit(__doc__)
    script, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    scenes = [p for p in re.split(r"\n\s*\n", script.read_text(encoding="utf-8")) if p.strip()]
    sgap = torch.zeros(1, int(model.sr * cfg["sentence_gap_s"]))
    cgap = torch.zeros(1, int(model.sr * cfg["scene_gap_s"]))
    full = []
    for i, para in enumerate(scenes, 1):
        parts = []
        for c in chunks(para, cfg["max_chars"]):
            parts += [say(c).cpu(), sgap]
        scene = torch.cat(parts[:-1], dim=1)
        ta.save(str(out / f"scene_{i:03d}.wav"), scene, model.sr)
        full += [scene, cgap]
        print(f"scene {i}/{len(scenes)}  {scene.shape[-1]/model.sr:.1f}s")
    ta.save(str(out / "narration_full.wav"), torch.cat(full[:-1], dim=1), model.sr)
    print(f"done -> {out}")

if __name__ == "__main__":
    main()
