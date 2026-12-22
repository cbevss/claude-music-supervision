#!/usr/bin/env python3
"""Profile tracks for ranking: tempo, key estimate, energy curve, intro length.

    python profile_track.py TRACK [TRACK ...] [--out profiles.json]

Needs numpy and librosa (which brings soundfile). WAV, FLAC, OGG and MP3 load
directly; convert AAC/M4A with FFmpeg first. All values are estimates: confirm
tempo by tapping and key by ear before relying on them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# Krumhansl-Schmuckler key profiles, tonic first (values as in music21 analysis/discrete.py).
MAJOR = (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
MINOR = (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)
SR = 22050
HOP = 512
ENERGY_HOP_S = 0.5
FLOOR_DB = 24.0


def estimate_key(chroma) -> dict:
    """Correlate a 12-bin chroma vector (C first) with all 24 rotated profiles."""
    import numpy as np
    vector = np.asarray(chroma, dtype=float)
    if vector.shape != (12,) or np.ptp(vector) <= 0:
        return {"tonic": None, "mode": None, "correlation": 0.0, "margin": 0.0, "confidence": "none",
                "runner_up": None}
    scores = []
    for mode, profile in (("major", MAJOR), ("minor", MINOR)):
        for tonic in range(12):
            r = float(np.corrcoef(vector, np.roll(profile, tonic))[0, 1])
            scores.append((r, NOTES[tonic], mode))
    scores.sort(key=lambda s: -s[0])
    best, second = scores[0], scores[1]
    margin = best[0] - second[0]
    confidence = "high" if best[0] >= 0.7 and margin >= 0.1 else "low" if margin < 0.05 else "medium"
    return {"tonic": best[1], "mode": best[2], "correlation": round(best[0], 3), "margin": round(margin, 3),
            "confidence": confidence, "runner_up": f"{second[1]} {second[2]}"}


def level_db(samples, sr: int, hop_s: float = ENERGY_HOP_S, window_s: float = 1.0):
    """RMS level in dBFS of a window centred on each hop."""
    import numpy as np
    y = np.asarray(samples, dtype=float)
    hop, half = int(round(hop_s * sr)), int(round(window_s * sr / 2))
    count = max(1, math.ceil(len(y) / hop))
    out = np.empty(count)
    for i in range(count):
        centre = i * hop + hop // 2
        piece = y[max(0, centre - half): centre + half]
        out[i] = 10 * np.log10(np.mean(piece ** 2) + 1e-12) if piece.size else -120.0
    return out


def energy_curve(levels_db, floor_db: float = FLOOR_DB):
    """Map levels to 0..1: 1 is the track's 95th percentile, 0 is floor_db below it."""
    import numpy as np
    levels = np.asarray(levels_db, dtype=float)
    top = np.percentile(levels, 95)
    return np.clip((levels - (top - floor_db)) / floor_db, 0.0, 1.0)


def beat_grid(beat_times, duration: float) -> list[float]:
    """Beat times extended to cover the whole file (trackers skip quiet ends)."""
    import numpy as np
    times = [float(t) for t in beat_times]
    if len(times) < 4:
        return [i * ENERGY_HOP_S for i in range(int(duration / ENERGY_HOP_S) + 1)]
    period = float(np.median(np.diff(times)))
    while times[0] - period > -0.25 * period:
        times.insert(0, max(0.0, times[0] - period))
    while times[-1] + period <= duration:
        times.append(times[-1] + period)
    times[0] = 0.0 if times[0] < 0.25 * period else times[0]
    return times


def intro_seconds(samples, sr: int, grid: list, span: int = 4, min_step_db: float = 3.0,
                  search: float = 0.45) -> float:
    """Where the lead-in ends: the biggest level rise in the first part of the track.

    Compares the mean level of the `span` beats after each beat with the `span`
    beats before it, within the first `search` fraction. A rise under
    min_step_db means the track starts at full arrangement (0.0).
    """
    import numpy as np
    y = np.asarray(samples, dtype=float)
    edges = [int(t * sr) for t in grid] + [len(y)]
    levels = np.array([10 * np.log10(np.mean(y[a:b] ** 2) + 1e-12) if b > a else -120.0
                       for a, b in zip(edges, edges[1:])])
    best_step, best_time = 0.0, 0.0
    for i in range(1, len(levels) - span + 1):
        if grid[i] > search * len(y) / sr:
            break
        step = float(levels[i:i + span].mean() - levels[max(0, i - span):i].mean())
        if step > best_step:
            best_step, best_time = step, grid[i]
    return round(best_time, 2) if best_step >= min_step_db else 0.0


def tempo_from_beats(beat_times, fallback: float) -> tuple[float, float | None]:
    """Least-squares beat period, and the interval spread (coefficient of variation).

    librosa's tempo is one autocorrelation lag (117.45 or 123.05 near 120 BPM at
    22050 Hz, hop 512); a line fitted through the beat times is much finer.
    """
    import numpy as np
    times = np.asarray(beat_times, dtype=float)
    if times.size < 8:
        return round(float(fallback), 2), None
    gaps = np.diff(times)
    period = float(np.median(gaps))
    if period <= 0:
        return round(float(fallback), 2), None
    index = np.concatenate([[0], np.cumsum(np.maximum(1, np.round(gaps / period)))])
    slope = float(np.polyfit(index, times, 1)[0])
    spread = float(np.std(gaps) / np.mean(gaps))
    return round(60.0 / slope, 2), round(spread, 3)


def profile(path: Path, start_bpm: float = 120.0) -> dict:
    try:
        import librosa
        import numpy as np
    except ImportError:
        raise SystemExit("profile_track needs numpy and librosa: python -m pip install librosa") from None
    y, sr = librosa.load(path, sr=SR, mono=True)
    if y.size < sr * 3:
        raise ValueError(f"{path.name}: shorter than 3 s")
    if float(np.max(np.abs(y))) < 1e-4:
        raise ValueError(f"{path.name}: silent")
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
    coarse, frames = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=HOP, start_bpm=start_bpm)
    beats = librosa.frames_to_time(frames, sr=sr, hop_length=HOP)
    bpm, spread = tempo_from_beats(beats, float(np.atleast_1d(coarse)[0]))
    harmonic = librosa.effects.harmonic(y)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr, hop_length=HOP).mean(axis=1)
    onsets = librosa.onset.onset_detect(onset_envelope=onset, sr=sr, hop_length=HOP)
    duration = y.size / sr
    levels = level_db(y, sr)
    grid = beat_grid(beats, duration)
    return {
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "duration_s": round(duration, 2),
        "tempo_bpm": bpm,
        "tempo_alternatives": [round(bpm / 2, 2), round(bpm * 2, 2)],
        "beat_interval_spread": spread,
        "beat_times_s": [round(float(t), 3) for t in grid],
        "key": estimate_key(chroma),
        "intro_s": intro_seconds(y, sr, grid),
        "onsets_per_s": round(len(onsets) / duration, 2),
        "level_dbfs": round(float(10 * np.log10(np.mean(y ** 2) + 1e-12)), 1),
        "energy_hop_s": ENERGY_HOP_S,
        "energy": [round(float(v), 3) for v in energy_curve(levels)],
    }


def expand(paths: list[Path]) -> list[Path]:
    """Expand wildcards the shell left alone (PowerShell and cmd do not expand them)."""
    out = []
    for path in paths:
        matches = [] if path.exists() or "*" not in path.name else sorted(path.parent.glob(path.name))
        out += matches or [path]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("tracks", nargs="+", type=Path)
    parser.add_argument("--start-bpm", type=float, default=120.0,
                        help="centre of the tempo prior; set near the brief to resolve half/double time")
    parser.add_argument("--out", type=Path, help="write JSON here instead of stdout")
    args = parser.parse_args(argv)
    results, failed = [], 0
    for path in expand(args.tracks):
        try:
            results.append(profile(path, args.start_bpm))
        except Exception as problem:  # one unreadable file must not lose the rest
            failed += 1
            print(f"error: {path.name}: {problem}", file=sys.stderr)
    text = json.dumps({"profiles": results}, indent=1) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
        for p in results:
            key = p["key"]
            print(f"{p['file']}: {p['tempo_bpm']} BPM, {key['tonic']} {key['mode']} ({key['confidence']}), "
                  f"intro {p['intro_s']} s, {p['duration_s']} s")
    else:
        sys.stdout.write(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
