"""Render simple Ren'Py voice statements with one of the local candidate voices."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from transformers import set_seed

from design_voices_100 import WAV, finish
from voice_bank import LANGUAGES, SCRIPTS

TOOL_DIR = Path(__file__).resolve().parent
GAME_DIR = TOOL_DIR.parents[1] / "game"
CLONE_MODEL = TOOL_DIR / ".runtime" / "voice-clone" / "model"
QUOTED = r'"(?:[^"\\]|\\.)*"'
VOICE_LINE = re.compile(
    rf"^[ \t]*voice[ \t]+(?P<clip>{QUOTED})[ \t]*\n"
    rf"[ \t]*[a-zA-Z_]\w*[ \t]+(?P<text>{QUOTED})[ \t]*$",
    re.MULTILINE,
)


def read_lines(script: Path) -> dict[Path, str]:
    source = script.read_text(encoding="utf-8-sig")
    matches = list(VOICE_LINE.finditer(source))
    count = len(re.findall(r"^[ \t]*voice\s+", source, re.MULTILINE))
    if not matches or len(matches) != count:
        raise ValueError("Each voice statement must be followed by a simple character dialogue line.")
    lines = {}
    voice_dir = (GAME_DIR / "audio/voice").resolve()
    for match in matches:
        target = (GAME_DIR / json.loads(match["clip"])).resolve()
        if not target.is_relative_to(voice_dir) or target.suffix != ".ogg":
            raise ValueError(f"Expected an OGG path under game/audio/voice: {target}")
        if target in lines:
            raise ValueError(f"Duplicate voice path: {target}")
        lines[target] = json.loads(match["text"])
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--voice-id", required=True)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--only", nargs="+", help="Render only these output filename stems.")
    parser.add_argument("--force", action="store_true", help="Replace existing audio.")
    parser.add_argument("--seed", type=int, default=45100)
    args = parser.parse_args()

    if not re.fullmatch(r"v[0-9]{3}", args.voice_id):
        parser.error("Use a candidate ID such as v100.")
    reference = WAV / f"{args.voice_id}_zh.wav"
    if not reference.is_file():
        parser.error(f"Reference WAV is missing: {reference}")

    lines = read_lines(args.script)
    if args.only and (unknown := set(args.only) - {p.stem for p in lines}):
        parser.error(f"Unknown output stems: {', '.join(sorted(unknown))}")
    pending = [
        (index, path, text)
        for index, (path, text) in enumerate(lines.items())
        if (not args.only or path.stem in args.only) and (args.force or not path.exists())
    ]
    if not pending:
        print("No audio to render. Use --force after editing an existing line.")
        return

    torch.set_num_threads(4)
    model = Qwen3TTSModel.from_pretrained(
        str(CLONE_MODEL),
        device_map=args.device,
        dtype=torch.bfloat16 if args.device.startswith("cuda") else torch.float32,
        attn_implementation="sdpa",
    )
    prompt = model.create_voice_clone_prompt(
        ref_audio=sf.read(reference, dtype="float32"),
        ref_text=SCRIPTS["zh"],
        x_vector_only_mode=True,
    )
    for index, path, text in pending:
        print(f"{args.voice_id} | {path.name} | {text}", flush=True)
        for attempt in range(3):
            set_seed(args.seed + index + 1000 * attempt)
            with torch.inference_mode():
                wavs, rate = model.generate_voice_clone(
                    text=text,
                    language=LANGUAGES["zh"],
                    voice_clone_prompt=prompt,
                    max_new_tokens=150,
                )
            samples = np.asarray(wavs[0], dtype=np.float32).squeeze()
            if (
                samples.ndim == 1
                and rate <= samples.size < 12 * rate
                and np.isfinite(samples).all()
                and np.max(np.abs(samples)) > 0.01
            ):
                samples = finish(samples, rate)
                path.parent.mkdir(parents=True, exist_ok=True)
                staging = path.with_suffix(".tmp")
                sf.write(staging, samples, rate, format="OGG", subtype="VORBIS")
                staging.replace(path)
                print(f"  Saved {samples.size / rate:.2f}s", flush=True)
                break
            print(f"  Rejected take {attempt + 1}", flush=True)
        else:
            raise RuntimeError(f"No usable take for {path.name}")


if __name__ == "__main__":
    main()
