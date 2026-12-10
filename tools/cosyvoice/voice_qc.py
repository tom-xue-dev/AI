"""Quality checks for the 100 candidate voices (run with the main CosyVoice venv).

    .runtime\venv\Scripts\python.exe voice_qc.py [--only v001 v002] [--langs zh ja en]

For every rendered clip: does Whisper hear the right sentence, how long is it, what is its pitch, and how
close is the speaker (CAM++ embedding) to the same voice's other languages and to the other voices.
Results go to claude-voice-100/qc.json; failing clips are listed with the command that re-renders them.
"""

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

TOOL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL_DIR))
from voice_bank import SCRIPTS, VOICES  # noqa: E402

RUNTIME = TOOL_DIR / ".runtime"
OUT = TOOL_DIR / "claude-voice-100"
WAV = RUNTIME / "voice-100" / "wav"
QC = OUT / "qc.json"
EMB = RUNTIME / "voice-100" / "embeddings.npz"

TRAD = str.maketrans("讓來帶參觀園", "让来带参观园")  # Whisper sometimes answers in traditional characters
THRESHOLD = {"zh": 0.72, "ja": 0.65, "en": 0.72}  # minimum text match against the script
SECONDS = {"zh": (2.5, 8.8), "ja": (3.5, 13.0), "en": (2.5, 10.0)}


def norm(text):
    return re.sub(r"[\W_]+", "", text.translate(TRAD).lower())


def match_ratio(expected, heard):
    return difflib.SequenceMatcher(None, norm(expected), norm(heard)).ratio()


class Evaluator:
    def __init__(self):
        import onnxruntime
        import torch
        import whisper

        self.torch = torch
        self.cuda = torch.cuda.is_available()
        self.asr = whisper.load_model("small", device="cuda" if self.cuda else "cpu", download_root=str(RUNTIME / "whisper"))
        self.campplus = onnxruntime.InferenceSession(
            str(RUNTIME / "model" / "campplus.onnx"), providers=["CPUExecutionProvider"]
        )

    @staticmethod
    def to16k(x, sr):
        from scipy.signal import resample_poly

        g = int(np.gcd(16000, sr))
        return resample_poly(x, 16000 // g, sr // g).astype(np.float32)

    def transcribe(self, x, sr, lang):
        result = self.asr.transcribe(
            self.to16k(x, sr),
            language=lang,
            fp16=self.cuda,
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt="以下是普通话的句子。" if lang == "zh" else None,
        )
        return result["text"].strip()

    def embed(self, x, sr):
        from torchaudio.compliance import kaldi

        feat = kaldi.fbank(self.torch.from_numpy(self.to16k(x, sr)).unsqueeze(0), num_mel_bins=80, dither=0, sample_frequency=16000)
        feat = feat - feat.mean(dim=0, keepdim=True)
        e = self.campplus.run(None, {self.campplus.get_inputs()[0].name: feat.unsqueeze(0).numpy()})[0].flatten()
        return e / np.linalg.norm(e)

    @staticmethod
    def pitch(x, sr):
        import pyworld

        f0, _ = pyworld.harvest(x.astype(np.float64), sr, f0_floor=70, f0_ceil=650, frame_period=10)
        voiced = f0[f0 > 0]
        return float(np.median(voiced)) if len(voiced) else 0.0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--langs", nargs="*", default=["zh", "ja", "en"])
    parser.add_argument("--redo", action="store_true", help="ignore cached results")
    args = parser.parse_args()

    qc = json.loads(QC.read_text(encoding="utf-8")) if QC.is_file() else {"clips": {}}
    emb_store = dict(np.load(EMB)) if EMB.is_file() else {}
    ev = Evaluator()
    voices = [v for v in VOICES if not args.only or v["id"] in args.only]
    for v in voices:
        for lang in args.langs:
            path = WAV / f"{v['id']}_{lang}.wav"
            key = f"{v['id']}_{lang}"
            if not path.is_file():
                continue
            stamp = path.stat().st_mtime
            if not args.redo and qc["clips"].get(key, {}).get("mtime") == stamp:
                continue
            x, sr = sf.read(path, dtype="float32")
            heard = ev.transcribe(x, sr, lang)
            ratio = match_ratio(SCRIPTS[lang], heard)
            seconds = len(x) / sr
            low, high = SECONDS[lang]
            qc["clips"][key] = {
                "mtime": stamp,
                "seconds": round(seconds, 2),
                "heard": heard,
                "match": round(ratio, 3),
                "f0": round(ev.pitch(x, sr)),
                "ok": bool(ratio >= THRESHOLD[lang] and low <= seconds <= high),
            }
            emb_store[key] = ev.embed(x, sr)
        print(f"{v['id']} checked", flush=True) if v["id"].endswith("0") else None
    np.savez(EMB, **emb_store)

    # per-voice cross-language similarity and nearest neighbours between voices
    qc["voices"] = {}
    for v in VOICES:
        e = {lang: emb_store.get(f"{v['id']}_{lang}") for lang in ("zh", "ja", "en")}
        item = {}
        for a, b in (("zh", "ja"), ("zh", "en"), ("ja", "en")):
            if e[a] is not None and e[b] is not None:
                item[f"cos_{a}_{b}"] = round(float(e[a] @ e[b]), 3)
        qc["voices"][v["id"]] = item
    ids = [v["id"] for v in VOICES if f"{v['id']}_zh" in emb_store]
    if len(ids) > 1:
        matrix = np.stack([emb_store[f"{i}_zh"] for i in ids])
        sim = matrix @ matrix.T
        np.fill_diagonal(sim, -1)
        for row, vid in enumerate(ids):
            order = np.argsort(-sim[row])[:3]
            qc["voices"][vid]["nearest"] = [{"id": ids[j], "cos": round(float(sim[row, j]), 3)} for j in order]
        upper = sim[np.triu_indices(len(ids), k=1)]
        qc["summary_zh_voices"] = {
            "voices": len(ids),
            "mean_cos": round(float(upper.mean()), 3),
            "pairs_over_0.80": int((upper > 0.80).sum()),
            "pairs_over_0.90": int((upper > 0.90).sum()),
            "mean_nearest_cos": round(float(sim.max(axis=1).mean()), 3),
        }
    QC.write_text(json.dumps(qc, ensure_ascii=False, indent=1), encoding="utf-8")

    # report
    for lang in args.langs:
        clips = {k: c for k, c in qc["clips"].items() if k.endswith(f"_{lang}")}
        bad = sorted(k.split("_")[0] for k, c in clips.items() if not c["ok"])
        print(f"{lang}: {len(clips)} clips, {len(bad)} failing" + (f": {' '.join(bad)}" if bad else ""))
        if bad:
            script = "design_voices_100.py" if lang == "zh" else "clone_voices_100.py"
            print(f"  re-render: python {script} {lang} --only {' '.join(bad)} --force")
    if "summary_zh_voices" in qc:
        print("zh voice distinctness:", qc["summary_zh_voices"])
    cross = [(v["cos_zh_ja"], v["cos_zh_en"]) for v in qc["voices"].values() if "cos_zh_ja" in v and "cos_zh_en" in v]
    if cross:
        arr = np.array(cross)
        print(f"same voice across languages: mean cos zh-ja={arr[:, 0].mean():.2f} zh-en={arr[:, 1].mean():.2f}")


if __name__ == "__main__":
    main()
