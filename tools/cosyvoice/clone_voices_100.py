"""Render the Japanese / English lines of every candidate in its own voice (Qwen3-TTS Base voice clone).

    .runtime\voice-design\venv\Scripts\python.exe clone_voices_100.py ja en [--batch 8] [--mode icl] [--only v001]

The reference is the voice's own Chinese clip (design_voices_100.py zh), so all three languages of a candidate
come from one speaker. Output, manifest and re-roll behaviour match design_voices_100.py.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from transformers import set_seed

from design_voices_100 import AUDIO, FRAMES, SECONDS, WAV, finish, load_manifest, save_manifest
from voice_bank import LANGUAGES, SCRIPTS, VOICES

TOOL_DIR = Path(__file__).resolve().parent
MODEL = TOOL_DIR / ".runtime" / "voice-clone" / "model"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("langs", nargs="+", choices=["ja", "en"])
    parser.add_argument("--only", nargs="*", help="voice ids to (re)render")
    # ICL decodes the reference together with each new clip, so a batch is ~2x the audio of design_voices_100.py:
    # 8 per batch filled the 8 GB card (plus the desktop) and stalled in paging; 4 stays well inside.
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--attempts", type=int, default=3)
    # Measured on 8 voices (CAM++ cosine to the Chinese reference): xvec ja 0.83 / en 0.77 (worst 0.73),
    # icl ja 0.73 / en 0.73 (worst 0.27: low-pitched voices drifted to another speaker). Intelligibility was equal.
    parser.add_argument("--mode", choices=["icl", "xvec"], default="xvec", help="xvec: speaker embedding only (default); icl: condition on the reference speech")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--seed-shift", type=int, default=0, help="added to every batch seed, to get a different take")
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()

    manifest = load_manifest()
    chosen = [v for v in VOICES if (not args.only or v["id"] in args.only) and (WAV / f"{v['id']}_zh.wav").is_file()]
    print(f"{len(chosen)} voices with a Chinese reference, mode={args.mode}, batch={args.batch}", flush=True)
    torch.set_num_threads(4)
    model = Qwen3TTSModel.from_pretrained(
        str(MODEL),
        device_map=args.device,
        dtype=torch.bfloat16 if args.device.startswith("cuda") else torch.float32,
        attn_implementation="sdpa",
    )
    prompts = {}
    for v in chosen:
        wav, rate = sf.read(WAV / f"{v['id']}_zh.wav", dtype="float32")
        prompts[v["id"]] = model.create_voice_clone_prompt(
            ref_audio=(wav, rate), ref_text=SCRIPTS["zh"], x_vector_only_mode=(args.mode == "xvec")
        )[0]
    started = time.time()
    for lang in args.langs:
        pending = [v for v in chosen if args.force or lang not in manifest["voices"][v["id"]]["clips"]]
        print(f"{lang}: {len(pending)} voices to render", flush=True)
        low, high = SECONDS[lang]
        for attempt in range(args.attempts):
            rejected = []
            for k in range(0, len(pending), args.batch):
                group = pending[k : k + args.batch]
                batch_seed = group[0]["seed"] + 20000 + 10000 * attempt + args.seed_shift
                set_seed(batch_seed)
                began = time.time()
                with torch.inference_mode():
                    wavs, rate = model.generate_voice_clone(
                        text=[SCRIPTS[lang]] * len(group),
                        language=[LANGUAGES[lang]] * len(group),
                        voice_clone_prompt=[prompts[v["id"]] for v in group],
                        max_new_tokens=FRAMES[lang],
                    )
                ok = 0
                for position, (v, wav) in enumerate(zip(group, wavs)):
                    audio = np.asarray(wav).squeeze()
                    seconds = len(audio) / rate
                    if not (np.isfinite(audio).all() and low <= seconds <= high):
                        rejected.append(v)
                        print(f"  {v['id']} {lang} rejected ({seconds:.1f}s)", flush=True)
                        continue
                    audio = finish(audio, rate)
                    sf.write(WAV / f"{v['id']}_{lang}.wav", audio, rate, subtype="PCM_16")
                    sf.write(AUDIO / f"{v['id']}_{lang}.ogg", audio, rate, format="OGG", subtype="VORBIS")
                    manifest["voices"][v["id"]]["clips"][lang] = {
                        "seconds": round(len(audio) / rate, 2),
                        "method": f"clone-{args.mode}",
                        "attempt": attempt,
                        "batch_seed": batch_seed,
                        "position": position,
                    }
                    ok += 1
                save_manifest(manifest)
                print(
                    f"{lang} attempt {attempt} {group[0]['id']}-{group[-1]['id']} took={time.time() - began:.1f}s"
                    f" ok={ok} rejected={len(group) - ok} elapsed={(time.time() - started) / 60:.1f}min",
                    flush=True,
                )
                torch.cuda.empty_cache()
            pending = rejected
            if not pending:
                break
        if pending:
            print(f"{lang}: no usable take for " + ", ".join(v["id"] for v in pending), flush=True)
    print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
