"""Generate an Ogg Vorbis line with a built-in CosyVoice speaker."""

import argparse
import math
import os
from pathlib import Path
import sys


TOOL_DIR = Path(__file__).resolve().parent
RUNTIME = TOOL_DIR / ".runtime"
UPSTREAM = RUNTIME / "CosyVoice"
MODEL = RUNTIME / "model"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?")
    parser.add_argument("--speaker", default="中文女")
    parser.add_argument("--list-speakers", action="store_true")
    parser.add_argument("--output", type=Path, default=TOOL_DIR / "hello.ogg")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if not args.list_speakers and not (args.text and args.text.strip()):
        parser.error("provide a line of text or use --list-speakers")
    if not math.isfinite(args.speed) or args.speed <= 0:
        parser.error("--speed must be a positive finite number")
    if args.output.suffix.lower() != ".ogg":
        parser.error("--output must end in .ogg")
    if not (MODEL / "spk2info.pt").is_file() or not (UPSTREAM / "cosyvoice").is_dir():
        parser.error("run tools/cosyvoice/setup.ps1 first")
    if args.cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

    sys.path[:0] = [str(UPSTREAM), str(UPSTREAM / "third_party" / "Matcha-TTS")]
    import soundfile
    import torch
    from cosyvoice.cli.cosyvoice import CosyVoice
    from cosyvoice.utils.common import set_all_random_seed

    set_all_random_seed(42)
    voice = CosyVoice(str(MODEL))
    speakers = voice.list_available_spks()
    if args.list_speakers:
        print("\n".join(speakers))
        return
    if args.speaker not in speakers:
        parser.error(f"unknown speaker {args.speaker!r}. Available: {', '.join(speakers)}")

    chunks = [
        result["tts_speech"].cpu()
        for result in voice.inference_sft(
            args.text, args.speaker, stream=False, speed=args.speed
        )
    ]
    if not chunks or not any(chunk.numel() for chunk in chunks):
        raise SystemExit("CosyVoice did not return any audio")
    audio = torch.cat(chunks, dim=-1).squeeze(0).float().numpy()
    peak = float(abs(audio).max())
    if peak > 0.89:
        audio *= 0.89 / peak
    args.output.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(args.output, audio, voice.sample_rate, format="OGG", subtype="VORBIS")
    print(f"{args.output.resolve()} ({len(audio) / voice.sample_rate:.2f} s)")


if __name__ == "__main__":
    main()
