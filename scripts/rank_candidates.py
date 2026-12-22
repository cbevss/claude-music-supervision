#!/usr/bin/env python3
"""Rank profiled tracks against a music brief, licence gate first.

    python rank_candidates.py BRIEF.json PROFILES.json [--ledger L.json --project P.json]

With a ledger and project, tracks the licence check blocks are excluded and listed
with the reason; a track with no ledger entry is excluded too. The score is a
shortlist aid. Listen to every shortlisted window against picture.
Standard library only. Exit status 1 if nothing is left to rank.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import licences  # noqa: E402
from ledger import InputError, load_json, load_ledger  # noqa: E402

DEFAULT_WEIGHTS = {"tempo": 0.3, "arc": 0.4, "mode": 0.15, "intro": 0.15}
POINTS = 24


def tempo_score(bpm: float, target: float, tolerance: float, half_double: bool) -> tuple[float, float]:
    """Return (score, the felt tempo used). 1.0 inside tolerance, 0 at three tolerances."""
    options = [(bpm, 1.0)]
    if half_double:
        options += [(bpm / 2, 0.85), (bpm * 2, 0.85)]
    best = (0.0, bpm)
    for felt, penalty in options:
        excess = max(0.0, abs(felt - target) - tolerance)
        score = penalty * max(0.0, 1.0 - excess / (2 * max(tolerance, 0.5)))
        if score > best[0]:
            best = (score, felt)
    return best


def interpolate(points: list, x: float) -> float:
    """Piecewise-linear arc; points are [position 0..1, energy 0..1], held flat outside."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y1 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def window_rmse(energy: list, hop_s: float, start_s: float, length_s: float, arc: list) -> float:
    total = 0.0
    for i in range(POINTS):
        x = (i + 0.5) / POINTS
        index = min(len(energy) - 1, int((start_s + x * length_s) / hop_s))
        total += (energy[index] - interpolate(arc, x)) ** 2
    return math.sqrt(total / POINTS)


def best_window(profile: dict, length_s: float, arc: list) -> tuple[float, float]:
    """(start time, RMSE) of the section whose energy best follows the arc.

    Starts are beat times when the profile has them, so the suggested in-point is
    on a beat (not necessarily a downbeat).
    """
    energy, hop = profile["energy"], profile["energy_hop_s"]
    latest = profile["duration_s"] - length_s
    starts = [0.0] + [t for t in profile.get("beat_times_s", []) if 0 < t <= latest]
    if len(starts) == 1:
        starts = [i * hop for i in range(int(max(0.0, latest) / hop) + 1)]
    return min(((s, window_rmse(energy, hop, s, length_s, arc)) for s in starts), key=lambda r: (r[1], r[0]))


def score_track(profile: dict, brief: dict, tags: dict) -> dict:
    spot = float(brief["spot_seconds"])
    tempo = brief.get("tempo_bpm") or {}
    parts, notes = {}, []
    if tempo.get("target"):
        parts["tempo"], felt = tempo_score(profile["tempo_bpm"], float(tempo["target"]),
                                           float(tempo.get("tolerance", 6)),
                                           bool(tempo.get("allow_half_double", True)))
        if felt != profile["tempo_bpm"]:
            notes.append(f"scored as {felt:g} BPM (half/double time); tap it to confirm the feel")
    start, rmse = 0.0, None
    if brief.get("energy_arc"):
        start, rmse = best_window(profile, spot, brief["energy_arc"])
        parts["arc"] = max(0.0, 1.0 - rmse / 0.5)
    wanted = brief.get("mode", "any")
    if wanted != "any":
        key = profile.get("key") or {}
        if key.get("confidence") in ("high", "medium"):
            parts["mode"] = 1.0 if key.get("mode") == wanted else 0.0
        else:
            parts["mode"] = 0.5
            notes.append("key estimate is weak; judge mood by ear")
    limit = brief.get("intro_max_seconds")
    if limit is not None:
        # Only the intro that survives into the chosen window delays the spot.
        remaining = max(0.0, profile["intro_s"] - start)
        parts["intro"] = 1.0 if remaining <= limit else max(0.0, 1.0 - (remaining - limit) / max(limit, 2.0))
    weights = {**DEFAULT_WEIGHTS, **brief.get("weights", {})}
    total = sum(weights.get(k, 0) for k in parts)
    score = sum(weights.get(k, 0) * v for k, v in parts.items()) / total if total else 0.0
    return {"file": profile["file"], "score": round(100 * score, 1),
            "parts": {k: round(v, 2) for k, v in parts.items()},
            "start_s": round(start, 2), "arc_rmse": None if rmse is None else round(rmse, 3),
            "tempo_bpm": profile["tempo_bpm"], "tags": tags, "notes": notes}


def hard_fail(profile: dict, brief: dict, tags: dict) -> str | None:
    if profile["duration_s"] < float(brief["spot_seconds"]):
        return f"shorter than the {brief['spot_seconds']} s spot (extending it is a music-editing job)"
    for tag, wanted in (brief.get("require_tags") or {}).items():
        if tags.get(tag) != wanted:
            return f"tag {tag!r} is {tags.get(tag, 'not recorded')!r}, brief requires {wanted!r}"
    return None


def rank(brief: dict, profiles: list, ledger: dict | None = None, project: dict | None = None,
         today=None) -> dict:
    if "spot_seconds" not in brief:
        raise InputError("brief needs spot_seconds")
    arc = brief.get("energy_arc")
    if arc and (any(len(p) != 2 or not all(0 <= v <= 1 for v in p) for p in arc)
                or [p[0] for p in arc] != sorted(p[0] for p in arc)):
        raise InputError("energy_arc must be [position, energy] pairs from 0 to 1 in position order")
    by_file = {e.get("file"): e for e in (ledger or {}).values() if e.get("file")}
    ranked, excluded = [], []
    for profile in profiles:
        entry = by_file.get(profile["file"])
        tags = {**(brief.get("track_tags", {}).get(profile["file"], {})), **((entry or {}).get("tags") or {})}
        reason = hard_fail(profile, brief, tags)
        licence_state = "not checked"
        if ledger is not None:
            if entry is None:
                reason = "licence: no ledger entry names this file"
            else:
                findings = licences.evaluate(entry, project, today)
                if entry.get("sha256") and entry["sha256"] != profile.get("sha256"):
                    findings.append({"level": "block", "code": "file-changed",
                                     "message": "audio differs from the file that was licensed"})
                licence_state = licences.verdict(findings)
                if licence_state == "BLOCKED":
                    reason = "licence: " + "; ".join(f["code"] for f in findings if f["level"] == "block")
        if reason:
            excluded.append({"file": profile["file"], "reason": reason})
            continue
        ranked.append({**score_track(profile, brief, tags), "licence": licence_state})
    ranked.sort(key=lambda r: (-r["score"], r["file"]))
    return {"ranked": ranked, "excluded": excluded}


def table(result: dict) -> str:
    lines = ["| rank | track | score | tempo | arc | mode | intro | in-point (s) | BPM | licence |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for i, row in enumerate(result["ranked"], 1):
        cells = [f"{row['parts'][k]:.2f}" if k in row["parts"] else "-" for k in ("tempo", "arc", "mode", "intro")]
        lines.append(f"| {i} | {row['file']} | {row['score']:.1f} | " + " | ".join(cells)
                     + f" | {row['start_s']:.2f} | {row['tempo_bpm']:.1f} | {row['licence']} |")
    for row in result["excluded"]:
        lines.append(f"\nexcluded: {row['file']}: {row['reason']}")
    for row in result["ranked"]:
        lines += [f"\nnote: {row['file']}: {note}" for note in row["notes"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("brief", type=Path)
    parser.add_argument("profiles", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--today", help="evaluate licence expiry as of YYYY-MM-DD")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", type=Path, help="also write the JSON result here")
    args = parser.parse_args(argv)
    if bool(args.ledger) != bool(args.project):
        parser.error("--ledger and --project go together")
    today = licences.parse_date(args.today) if args.today else None
    if args.today and not today:
        parser.error("--today must be YYYY-MM-DD")
    try:
        result = rank(load_json(args.brief), load_json(args.profiles).get("profiles", []),
                      load_ledger(args.ledger) if args.ledger else None,
                      load_json(args.project) if args.project else None, today)
    except InputError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2) if args.json else table(result))
    return 0 if result["ranked"] else 1


if __name__ == "__main__":
    sys.exit(main())
