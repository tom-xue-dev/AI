"""Render Ren'Py dialogue and narration with the local candidate voice bank."""

import argparse
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    rf"[ \t]*(?:(?P<speaker>[a-zA-Z_]\w*)[ \t]+)?(?P<text>{QUOTED})[ \t]*$",
    re.MULTILINE,
)


def read_lines(script: Path) -> dict[Path, tuple[str, str]]:
    source = script.read_text(encoding="utf-8-sig")
    matches = list(VOICE_LINE.finditer(source))
    count = len(re.findall(r"^[ \t]*voice\s+", source, re.MULTILINE))
    if not matches or len(matches) != count:
        raise ValueError("Each voice statement must be followed by a single-line dialogue or narration statement.")
    lines = {}
    voice_dir = (GAME_DIR / "audio/voice").resolve()
    for match in matches:
        target = (GAME_DIR / json.loads(match["clip"])).resolve()
        if not target.is_relative_to(voice_dir) or target.suffix != ".ogg":
            raise ValueError(f"Expected an OGG path under game/audio/voice: {target}")
        if target in lines:
            raise ValueError(f"Duplicate voice path: {target}")
        lines[target] = (match["speaker"] or "narrator", json.loads(match["text"]))
    return lines


def normalize_voice_id(value: str) -> str:
    match = re.fullmatch(r"v(\d{3,4})", value) if isinstance(value, str) else None
    if not match or not 1 <= int(match[1]) <= 100:
        raise ValueError(f"Expected a voice ID from v001 through v100, got {value!r}.")
    return f"v{int(match[1]):03d}"


def voice_reference(voice_id: str) -> Path:
    wav = WAV / f"{voice_id}_zh.wav"
    if wav.is_file():
        return wav
    ogg = TOOL_DIR / "claude-voice-100" / "audio" / f"{voice_id}_zh.ogg"
    if ogg.is_file():
        return ogg
    raise ValueError(f"Chinese reference for {voice_id} is missing: {wav} or {ogg}")


def save_voice(path: Path, samples: np.ndarray, rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        sf.write(staging, samples, rate, format="OGG", subtype="VORBIS")
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    voice_option = parser.add_mutually_exclusive_group(required=True)
    voice_option.add_argument("--voice-id", help="Use one candidate voice for the entire script.")
    voice_option.add_argument("--voices", type=Path, help="JSON mapping of Ren'Py speaker IDs to candidate voices.")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--only", nargs="+", help="Render only these output filename stems.")
    parser.add_argument("--force", action="store_true", help="Replace existing audio.")
    parser.add_argument("--seed", type=int, default=45100)
    args = parser.parse_args()

    try:
        lines = read_lines(args.script)
        speakers = {speaker for speaker, _ in lines.values()}
        if args.voices:
            config = json.loads(args.voices.read_text(encoding="utf-8-sig"))
            if not isinstance(config, dict):
                raise ValueError("The voice config must map Ren'Py speaker IDs to candidate voice IDs.")
            voices = {speaker: normalize_voice_id(voice_id) for speaker, voice_id in config.items()}
            if missing := speakers.difference(voices):
                raise ValueError(f"Missing voice config for: {', '.join(sorted(missing))}")
        else:
            voice_id = normalize_voice_id(args.voice_id)
            voices = dict.fromkeys(speakers, voice_id)
        references = {voice_id: voice_reference(voice_id) for voice_id in {voices[speaker] for speaker in speakers}}
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.only and (unknown := set(args.only) - {p.stem for p in lines}):
        parser.error(f"Unknown output stems: {', '.join(sorted(unknown))}")
    pending = [
        (index, path, voices[speaker], text)
        for index, (path, (speaker, text)) in enumerate(lines.items())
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
    prompts = {
        voice_id: model.create_voice_clone_prompt(
            ref_audio=sf.read(references[voice_id], dtype="float32"),
            ref_text=SCRIPTS["zh"],
            x_vector_only_mode=True,
        )
        for voice_id in dict.fromkeys(item[2] for item in pending)
    }
    for index, path, voice_id, text in pending:
        # Ren'Py timing and formatting tags are display metadata.
        spoken = re.sub(r"(?<!\{)\{[^{}]*\}", "", text).replace("{{", "{")
        length = len(re.sub(r"[^\w]", "", spoken))
        min_seconds = max(0.65, length / 9.0)
        max_seconds = max(8.0, 3.0 + length / 2.0)
        print(f"{voice_id} | {path.name} | {spoken}", flush=True)
        for attempt in range(3):
            set_seed(args.seed + index + 1000 * attempt)
            with torch.inference_mode():
                wavs, rate = model.generate_voice_clone(
                    text=spoken,
                    language=LANGUAGES["zh"],
                    voice_clone_prompt=prompts[voice_id],
                    max_new_tokens=max(150, round(max_seconds * 12.5) + 20),
                )
            samples = np.asarray(wavs[0], dtype=np.float32).squeeze()
            if (
                samples.ndim == 1
                and min_seconds <= samples.size / rate <= max_seconds
                and np.isfinite(samples).all()
                and np.max(np.abs(samples)) > 0.01
            ):
                samples = finish(samples, rate)
                save_voice(path, samples, rate)
                print(f"  Saved {samples.size / rate:.2f}s", flush=True)
                break
            print(f"  Rejected take {attempt + 1}", flush=True)
        else:
            raise RuntimeError(f"No usable take for {path.name}")


if __name__ == "__main__":
    main()
