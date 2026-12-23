"""Synthesise every spoken line with Kokoro (Apache-2.0, runs offline on CPU) and write
build/voices/<id>.wav (24 kHz mono), build/voices.json (durations + 24 fps mouth envelopes) and
build/timeline.json (the plan fitted to the real durations).

    python voices.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

import timeline as T

OUT = T.HERE / "build"


def envelope(samples: np.ndarray, sr: int) -> list[float]:
    """Mouth opening per 1/24 s: RMS, normalised, lightly smoothed, gated so pauses close the mouth."""
    hop = sr // T.FPS
    n = int(np.ceil(len(samples) / hop))
    rms = np.array([np.sqrt(np.mean(samples[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    rms = rms / (np.percentile(rms, 95) + 1e-9)
    rms = np.convolve(rms, [0.25, 0.5, 0.25], "same")
    rms[rms < 0.12] = 0
    return [round(float(min(1.0, v)), 3) for v in rms]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--voices", required=True)
    a = ap.parse_args(argv)
    from kokoro_onnx import Kokoro
    k = Kokoro(a.model, a.voices)
    (OUT / "voices").mkdir(parents=True, exist_ok=True)
    meta = {}
    for line in [l for s in T.plan() for l in s["lines"]]:
        text = line["en"].replace("|", " ")
        samples, sr = k.create(text, voice=T.VOICES[line["who"]], speed=T.SPEED[line["who"]], lang=T.LANG[line["who"]])
        samples = np.asarray(samples, dtype=np.float32)
        nz = np.nonzero(np.abs(samples) > 0.004)[0]                 # trim leading/trailing silence
        if len(nz):
            samples = samples[max(0, nz[0] - 240): nz[-1] + 2400]
        sf.write(OUT / "voices" / f"{line['id']}.wav", samples, sr)
        meta[line["id"]] = {"sr": sr, "dur": len(samples) / sr, "env": envelope(samples, sr), "who": line["who"]}
        print(line["id"], line["who"], f"{meta[line['id']]['dur']:.2f}s", text)
    (OUT / "voices.json").write_text(json.dumps(meta))
    tl = T.plan({k: v["dur"] for k, v in meta.items()})
    (OUT / "timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    print(f"total {sum(s['len'] for s in tl):.1f}s")


if __name__ == "__main__":
    main()
