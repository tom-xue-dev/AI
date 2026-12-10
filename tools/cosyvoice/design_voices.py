"""Render the Claude campus line in several designed voices (Qwen3-TTS VoiceDesign).

Run with the voice-design venv:
    .runtime\voice-design\venv\Scripts\python.exe design_voices.py [slug ...] [--seed-shift N]

Each candidate is written to claude-voice-candidates/ as mono Ogg Vorbis (game-ready)
plus a WAV copy for quick auditioning, and recorded in manifest.json.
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

TOOL_DIR = Path(__file__).resolve().parent
MODEL = TOOL_DIR / ".runtime" / "voice-design" / "model"
OUT = TOOL_DIR / "claude-voice-candidates"
LINE = "你好，我叫Claude，今天就让我来带你参观校园。"

TARGET_RMS = 0.10  # same perceived loudness for every candidate
PEAK_LIMIT = 0.89
MIN_SECONDS, MAX_SECONDS = 2.5, 11.0

VOICES = [
    {
        "slug": "01-bookish",
        "label": "清透书卷少女",
        "seed": 101,
        "direction": "中文校园视觉小说的近距离对白。说话人是文静的少女，声音清透偏柔，中高音区，吐字轻而清楚。她合上手里的书，第一次抬眼和新同学打招呼。家中重礼，所以介绍自己的名字很认真；停半拍，再温和地提出带对方参观。普通话自然，英文名Claude连贯念出。像只对眼前一个人说，平实、含蓄。",
    },
    {
        "slug": "02-senpai",
        "label": "温柔稳重学姐",
        "seed": 202,
        "direction": "温柔稳重的学姐，普通话对白。声音成熟柔润，中低音区，气息饱满而放松，音色温暖，让人觉得安心可靠，语速偏慢，从容不迫。她站在校门口，微笑着向刚入学的新生介绍自己，英文名Claude念得清晰自然；说到要带对方参观校园时，语气里有一点可靠的笑意，像在说“交给我就好”。近距离、亲切，不刻意表演。",
    },
    {
        "slug": "03-bright",
        "label": "明朗元气向导",
        "seed": 303,
        "direction": "活泼明朗的少女，普通话对白。声音清亮透明，中高音区，咬字轻快有弹性，笑意明显，语调自然上扬。她是迎新日的校园向导，朝新同学挥手打招呼，报出名字时干脆爽朗；“今天就让我来”带一点小小的得意，邀请对方参观时越说越开心。语速轻快但不赶，不尖不嗲，元气但不吵闹，英文名Claude读得清楚。",
    },
    {
        "slug": "04-cool",
        "label": "清冷优雅大小姐",
        "seed": 404,
        "direction": "优雅沉静的少女，普通话对白。声线偏冷，纤细而干净，中音区略低，音量不大，吐字端正，几乎不带气声，情绪克制含蓄。她出身讲究礼仪的家庭，向陌生同学问好时从容、略带距离感，名字一字一字清楚地说出，英文名Claude字正腔圆；说到带对方参观校园时，语气只是微微放软，依然矜持。语速偏慢，像在安静的走廊里说话。",
    },
    {
        "slug": "05-sweet",
        "label": "软糯甜美邻家少女",
        "seed": 505,
        "direction": "软糯甜美的少女，普通话对白。声音年轻、柔软、偏甜，高音区，音量轻，带一点害羞和小心翼翼，尾音轻轻收住，像凑近耳边说话。她第一次当向导，有点紧张，先小声问好，报出名字时认真又可爱，英文名Claude念得清楚；邀请对方参观校园时鼓起勇气，语气变得开心明亮。语速不快，自然亲切，不夸张不做作。",
    },
    {
        "slug": "06-neutral",
        "label": "中性清澈青年音",
        "seed": 606,
        "direction": "中性偏清澈的年轻声线，普通话对白，介于少年与少女之间。音色干净清爽，中音区，不甜不腻，共鸣平稳，咬字利落，语速适中。说话人是沉稳可靠的同龄伙伴，大方地自我介绍，英文名Claude念得标准流畅；说到带对方参观校园时带着期待的笑意，像对朋友说“跟我来吧”。真实自然，带一点书卷气。",
    },
    {
        "slug": "07-alto",
        "label": "低沉温润女中音",
        "seed": 707,
        "direction": "低沉温润的年轻女声，普通话对白，女中音，音区明显偏低，嗓音厚实而有磁性，共鸣在胸腔，语速平缓，沉稳从容。她是气质成熟的学姐，微笑着向新同学自我介绍，英文名Claude念得清晰；说到带对方参观校园时放得更柔，带着让人安心的笑意。近距离，不甜不尖，不刻意表演。",
    },
]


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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slugs", nargs="*", help="candidates to render (default: all)")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--seed-shift", type=int, default=0, help="re-roll: added to every seed")
    args = parser.parse_args()

    known = {voice["slug"]: voice for voice in VOICES}
    unknown = [slug for slug in args.slugs if slug not in known]
    if unknown:
        parser.error(f"unknown candidates {unknown}. Available: {', '.join(known)}")
    chosen = [known[slug] for slug in args.slugs] if args.slugs else VOICES

    OUT.mkdir(exist_ok=True)
    torch.set_num_threads(4)
    started = time.time()
    model = Qwen3TTSModel.from_pretrained(
        str(MODEL),
        device_map=args.device,
        dtype=torch.bfloat16 if args.device.startswith("cuda") else torch.float32,
        attn_implementation="sdpa",
    )
    print(f"model loaded in {time.time() - started:.1f}s", flush=True)

    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    for voice in chosen:
        for attempt in range(3):
            seed = voice["seed"] + args.seed_shift + attempt * 1000
            set_seed(seed)
            began = time.time()
            with torch.inference_mode():
                wavs, rate = model.generate_voice_design(
                    text=LINE, language="Chinese", instruct=voice["direction"], max_new_tokens=160
                )
            audio = np.asarray(wavs[0]).squeeze()
            seconds = len(audio) / rate
            good = bool(np.isfinite(audio).all()) and MIN_SECONDS <= seconds <= MAX_SECONDS
            print(
                f"{voice['slug']} seed={seed} raw={seconds:.2f}s took={time.time() - began:.1f}s"
                f" {'ok' if good else 'REJECTED, retrying'}",
                flush=True,
            )
            if good:
                break
        else:
            print(f"{voice['slug']}: no usable take", flush=True)
            continue
        audio = finish(audio, rate)
        sf.write(OUT / f"{voice['slug']}.wav", audio, rate, subtype="PCM_16")
        sf.write(OUT / f"{voice['slug']}.ogg", audio, rate, format="OGG", subtype="VORBIS")
        manifest[voice["slug"]] = {
            "label": voice["label"],
            "seed": seed,
            "seconds": round(len(audio) / rate, 2),
            "text": LINE,
            "direction": voice["direction"],
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if torch.cuda.is_available():
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB", flush=True)


if __name__ == "__main__":
    main()
