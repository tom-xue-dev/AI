"""Render the Claude line for the 100 candidate voices with Qwen3-TTS VoiceDesign (resumable).

    .runtime\voice-design\venv\Scripts\python.exe design_voices_100.py zh [--batch 8] [--only v001 v002]

Writes claude-voice-100/audio/vNNN_<lang>.ogg (game-ready mono Ogg Vorbis), keeps lossless WAV copies in
.runtime/voice-100/wav/ (used as references / for QC) and records everything in claude-voice-100/manifest.json.
Clips with an implausible length (usually a take that never ended, or one that stopped early) are re-rolled.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from transformers import set_seed

from voice_bank import LANGUAGES, SCRIPTS, VOICES

TOOL_DIR = Path(__file__).resolve().parent
MODEL = TOOL_DIR / ".runtime" / "voice-design" / "model"
OUT = TOOL_DIR / "claude-voice-100"
AUDIO = OUT / "audio"
WAV = TOOL_DIR / ".runtime" / "voice-100" / "wav"
MANIFEST = OUT / "manifest.json"

TARGET_RMS = 0.10  # same perceived loudness for every candidate
PEAK_LIMIT = 0.89
FRAMES = {"zh": 110, "ja": 165, "en": 130}  # generation cap at 12.5 frames/s
SECONDS = {"zh": (2.5, 8.8), "ja": (3.5, 13.0), "en": (2.5, 10.0)}  # plausible clip length


def finish(audio, rate):
    """Trim silence, fade the edges and match loudness across candidates."""
    audio = np.asarray(audio, dtype=np.float32).squeeze()
    floor = float(np.abs(audio).max()) * 0.02
    voiced = np.flatnonzero(np.abs(audio) > floor)
    start = max(0, int(voiced[0]) - int(0.15 * rate))
    end = min(len(audio), int(voiced[-1]) + int(0.30 * rate))
    audio = audio[start:end].copy()
    fade = int(0.02 * rate)
    audio[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
    audio[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    active = audio[np.abs(audio) > floor]
    rms = float(np.sqrt(np.mean(np.square(active))))
    peak = float(np.abs(audio).max())
    return audio * min(TARGET_RMS / rms, PEAK_LIMIT / peak)


def load_manifest():
    if MANIFEST.is_file():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"script": SCRIPTS, "voices": {}}


def save_manifest(manifest):
    tmp = MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("lang", choices=list(LANGUAGES), nargs="?", default="zh")
    parser.add_argument("--only", nargs="*", help="voice ids to (re)render, e.g. v001 v017")
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--force", action="store_true", help="re-render voices that already have this clip")
    parser.add_argument("--seed-shift", type=int, default=0, help="added to every batch seed, to get a different take")
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()

    lang = args.lang
    OUT.mkdir(exist_ok=True)
    AUDIO.mkdir(exist_ok=True)
    WAV.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    chosen = [v for v in VOICES if not args.only or v["id"] in args.only]
    for v in chosen:
        entry = manifest["voices"].setdefault(v["id"], {k: v[k] for k in ("id", "group", "group_name", "label", "code", "description", "seed")})
        entry.setdefault("clips", {})
    pending = [v for v in chosen if args.force or lang not in manifest["voices"][v["id"]]["clips"]]
    print(f"{lang}: {len(pending)} of {len(chosen)} voices to render, batch={args.batch}", flush=True)
    if not pending:
        return

    torch.set_num_threads(4)
    model = Qwen3TTSModel.from_pretrained(
        str(MODEL),
        device_map=args.device,
        dtype=torch.bfloat16 if args.device.startswith("cuda") else torch.float32,
        attn_implementation="sdpa",
    )
    low, high = SECONDS[lang]
    started = time.time()
    for attempt in range(args.attempts):
        rejected = []
        for k in range(0, len(pending), args.batch):
            group = pending[k : k + args.batch]
            batch_seed = group[0]["seed"] + 10000 * attempt + args.seed_shift
            set_seed(batch_seed)
            began = time.time()
            with torch.inference_mode():
                wavs, rate = model.generate_voice_design(
                    text=[SCRIPTS[lang]] * len(group),
                    language=[LANGUAGES[lang]] * len(group),
                    instruct=[v["instruct"] for v in group],
                    max_new_tokens=FRAMES[lang],
                )
            ok = 0
            for position, (v, wav) in enumerate(zip(group, wavs)):
                audio = np.asarray(wav).squeeze()
                seconds = len(audio) / rate
                if not (np.isfinite(audio).all() and low <= seconds <= high):
                    rejected.append(v)
                    print(f"  {v['id']} rejected ({seconds:.1f}s)", flush=True)
                    continue
                audio = finish(audio, rate)
                sf.write(WAV / f"{v['id']}_{lang}.wav", audio, rate, subtype="PCM_16")
                sf.write(AUDIO / f"{v['id']}_{lang}.ogg", audio, rate, format="OGG", subtype="VORBIS")
                manifest["voices"][v["id"]]["clips"][lang] = {
                    "seconds": round(len(audio) / rate, 2),
                    "method": "design",
                    "attempt": attempt,
                    "batch_seed": batch_seed,
                    "position": position,
                }
                ok += 1
            save_manifest(manifest)
            print(
                f"attempt {attempt} {group[0]['id']}-{group[-1]['id']} took={time.time() - began:.1f}s ok={ok}"
                f" rejected={len(group) - ok} elapsed={(time.time() - started) / 60:.1f}min",
                flush=True,
            )
            torch.cuda.empty_cache()
        pending = rejected
        if not pending:
            break
    if pending:
        print("no usable take for: " + ", ".join(v["id"] for v in pending), flush=True)
    print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
