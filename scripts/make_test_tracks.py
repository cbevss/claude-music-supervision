#!/usr/bin/env python3
"""Synthesise test tracks with known tempo, key, intro length and energy shape.

    python make_test_tracks.py --out DIR            the four demo tracks
    python make_test_tracks.py --out DIR --bpm 96 --key A --mode minor --intro-bars 2 --bars 20

The tracks are original, synthetic and free to use; they exist to check the
profiler and to run the examples, not to sound good. Needs numpy.
"""
from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
SR = 22050
# Chord roots in semitones above the tonic, with the chord's third (4 major, 3 minor).
PROGRESSIONS = {"major": ((0, 4), (5, 4), (7, 4), (0, 4)), "minor": ((0, 3), (5, 3), (7, 3), (0, 3))}
# name: bpm, key, mode, intro bars, total bars, shape
DEMO = {
    "lantern_drive": (100.0, "D", "major", 2, 20, "build"),
    "paper_harbour": (84.0, "A", "minor", 4, 16, "flat"),
    "copper_sprint": (128.0, "G", "major", 1, 24, "flat"),
    "glass_orchard": (96.0, "E", "major", 6, 20, "build"),
}


def synthesise(bpm: float, key: str, mode: str, intro_bars: int, bars: int, shape: str = "flat", seed: int = 7):
    """Return mono float samples in [-1, 1] at SR. 4/4, one chord per bar."""
    import numpy as np
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    total = int(round(bars * 4 * beat * SR))
    out = np.zeros(total)
    tonic = 261.6256 * 2 ** (NOTES.index(key) / 12)  # from middle C upwards

    def add(start_s: float, signal):
        start = int(round(start_s * SR))
        end = min(total, start + signal.size)
        if end > start:
            out[start:end] += signal[: end - start]

    def tone(freq: float, seconds: float, amp: float, decay: float):
        t = np.arange(int(seconds * SR)) / SR
        env = np.minimum(1.0, t / 0.01) * np.exp(-t / decay) * np.minimum(1.0, (seconds - t) / 0.02)
        wave_ = sum(np.sin(2 * np.pi * freq * h * t) / h ** 2 for h in (1, 2, 3))
        return amp * env * wave_

    for bar in range(bars):
        root, third = PROGRESSIONS[mode][bar % 4]
        intro = bar < intro_bars
        level = 0.18 if intro else 1.0
        if shape == "build" and not intro:
            level = 0.3 + 0.7 * (bar - intro_bars) / max(1, bars - intro_bars - 1)
        bar_start = bar * 4 * beat
        for semitone in (root, root + third, root + 7):
            add(bar_start, tone(tonic * 2 ** (semitone / 12), 4 * beat, 0.09 * level, 6.0))
        for i in range(4):
            when = bar_start + i * beat
            add(when, tone(tonic * 2 ** (root / 12) / 4, beat * 0.9, 0.22 * level, 0.4))
            t = np.arange(int(0.12 * SR)) / SR
            kick = np.sin(2 * np.pi * (50 * t + 40 * 0.03 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / 0.05)
            add(when, (0.45 if not intro else 0.12) * level * kick)
            if not intro:
                noise = rng.standard_normal(int(0.04 * SR))
                hat = np.diff(noise, prepend=0.0) * np.exp(-np.arange(noise.size) / (0.008 * SR))
                add(when + beat / 2, 0.06 * level * hat)
    return np.clip(out * 0.8, -1.0, 1.0)


def write_wav(path: Path, samples) -> None:
    import numpy as np
    data = np.round(np.asarray(samples) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(SR)
        stream.writeframes(data.tobytes())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bpm", type=float, help="make one track with these settings instead of the demo set")
    parser.add_argument("--key", choices=NOTES, default="C")
    parser.add_argument("--mode", choices=("major", "minor"), default="major")
    parser.add_argument("--intro-bars", type=int, default=2)
    parser.add_argument("--bars", type=int, default=16)
    parser.add_argument("--shape", choices=("flat", "build"), default="flat")
    parser.add_argument("--name", default="custom")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    if args.bpm is not None and not (40 <= args.bpm <= 220 and args.bars > args.intro_bars >= 0):
        parser.error("need 40 <= bpm <= 220 and bars > intro-bars >= 0")
    try:
        import numpy  # noqa: F401
    except ImportError:
        print("error: needs numpy: python -m pip install numpy", file=sys.stderr)
        return 2
    specs = DEMO if args.bpm is None else {
        args.name: (args.bpm, args.key, args.mode, args.intro_bars, args.bars, args.shape)}
    args.out.mkdir(parents=True, exist_ok=True)
    truth = {}
    for name, (bpm, key, mode, intro, bars, shape) in specs.items():
        write_wav(args.out / f"{name}.wav", synthesise(bpm, key, mode, intro, bars, shape, args.seed))
        truth[f"{name}.wav"] = {"bpm": bpm, "key": key, "mode": mode, "intro_s": round(intro * 240 / bpm, 2),
                                "duration_s": round(bars * 240 / bpm, 2), "shape": shape}
    (args.out / "ground_truth.json").write_text(json.dumps(truth, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(truth)} track(s) and ground_truth.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
