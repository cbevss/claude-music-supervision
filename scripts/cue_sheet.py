#!/usr/bin/env python3
"""Build a music cue sheet (CSV, Markdown or JSON) from a ledger and a project.

    python cue_sheet.py LEDGER.json PROJECT.json [--format csv|md|json] [--usage-labels codes|apra]

Cue in and out are timecodes at the project's frame_rate (23.976, 24, 25, 29.97,
30, 50, 59.94, 60). A ';' before the frames means drop-frame (29.97 and 59.94
only). Shares, ISRC and ISWC are checked; problems go to stderr and give exit 1.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger import InputError, load_json, load_ledger  # noqa: E402

RATES = {"23.976": (Fraction(24000, 1001), 24), "24": (Fraction(24), 24), "25": (Fraction(25), 25),
         "29.97": (Fraction(30000, 1001), 30), "30": (Fraction(30), 30), "50": (Fraction(50), 50),
         "59.94": (Fraction(60000, 1001), 60), "60": (Fraction(60), 60)}
USAGE = {"BI": "Background instrumental", "BV": "Background vocal", "VI": "Visual instrumental",
         "VV": "Visual vocal", "MT": "Main title theme", "ET": "End title theme", "LOGO": "Logo"}
APRA = {"BI": "Background", "BV": "Background", "VI": "Featured/Visual", "VV": "Featured/Visual",
        "MT": "Opening Theme", "ET": "Closing Theme", "LOGO": "Logo"}
COLUMNS = ("cue", "title", "in", "out", "duration", "usage", "composers", "publishers", "performer",
           "isrc", "iswc", "library_or_source")


def timecode_to_frames(text: str, rate: str) -> int:
    """HH:MM:SS:FF (or HH:MM:SS;FF drop-frame) to a frame count from zero."""
    if rate not in RATES:
        raise InputError(f"frame_rate {rate!r} is not one of {', '.join(RATES)}")
    found = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2})([:;])(\d{2})", str(text))
    if not found:
        raise InputError(f"timecode {text!r} is not HH:MM:SS:FF")
    hours, minutes, seconds, frames = (int(found.group(i)) for i in (1, 2, 3, 5))
    nominal = RATES[rate][1]
    if minutes > 59 or seconds > 59 or frames >= nominal:
        raise InputError(f"timecode {text!r} is out of range at {rate} fps")
    total = (hours * 3600 + minutes * 60 + seconds) * nominal + frames
    if found.group(4) == ";":
        if rate not in ("29.97", "59.94"):
            raise InputError(f"drop-frame timecode is only defined for 29.97 and 59.94, not {rate}")
        dropped = nominal // 15  # 2 frame numbers at 29.97, 4 at 59.94
        whole = hours * 60 + minutes
        if seconds == 0 and whole % 10 and frames < dropped:
            raise InputError(f"timecode {text!r} does not exist in drop-frame")
        total -= dropped * (whole - whole // 10)
    return total


def cue_seconds(start: str, end: str, rate: str) -> float:
    frames = timecode_to_frames(end, rate) - timecode_to_frames(start, rate)
    if frames <= 0:
        raise InputError(f"cue out {end} is not after cue in {start}")
    return float(frames / RATES[rate][0])


def mmss(seconds: float) -> str:
    """Whole seconds, half up; a cue shorter than half a second still shows 0:01."""
    whole = max(1, int(seconds + 0.5))
    return f"{whole // 60}:{whole % 60:02d}"


def valid_isrc(text: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}\d{7}", text.replace("-", "").replace(" ", "")))


def valid_iswc(text: str) -> bool:
    """T + 9 digits + check digit: (10 - (1 + sum(i*d_i)) mod 10) mod 10."""
    bare = re.sub(r"[-. ]", "", text)
    if not re.fullmatch(r"T\d{10}", bare):
        return False
    digits = [int(c) for c in bare[1:]]
    total = 1 + sum(i * d for i, d in enumerate(digits[:9], 1))
    return (10 - total % 10) % 10 == digits[9]


def share_problem(writers: list, publishers: list) -> str | None:
    """Accept writers=100 and publishers=100, or the two sides totalling 100."""
    w = sum(float(p.get("share", 0)) for p in writers)
    p = sum(float(x.get("share", 0)) for x in publishers)
    if abs(w - 100) < 0.01 and (not publishers or abs(p - 100) < 0.01):
        return None
    if abs(w + p - 100) < 0.01:
        return None
    return f"shares do not add up: writers {w:g}%, publishers {p:g}%"


def party(item: dict) -> str:
    detail = [str(item[k]) for k in ("pro",) if item.get(k)]
    if item.get("ipi"):
        detail.append(f"IPI {item['ipi']}")
    if item.get("share") is not None:
        detail.append(f"{float(item['share']):g}%")
    return item.get("name", "?") + (f" ({', '.join(detail)})" if detail else "")


def build(table: dict, project: dict, labels: str = "codes") -> tuple[list[dict], list[str]]:
    rate = str(project.get("frame_rate", ""))
    rows, problems = [], []
    cues = project.get("cues") or []
    if not cues:
        raise InputError("the project has no cues")
    for cue in cues:
        if not cue.get("in") or not cue.get("out"):
            raise InputError(f"cue for {cue.get('track_id')!r} needs 'in' and 'out' timecodes")
    ordered = sorted(cues, key=lambda c: timecode_to_frames(c.get("in", ""), rate))
    for number, cue in enumerate(ordered, 1):
        entry = table.get(cue.get("track_id"))
        if entry is None:
            raise InputError(f"cue {number}: {cue.get('track_id')!r} is not in the ledger")
        usage = cue.get("usage", "")
        if usage not in USAGE:
            raise InputError(f"cue {number}: usage {usage!r} is not one of {', '.join(USAGE)}")
        writers, publishers = entry.get("writers") or [], entry.get("publishers") or []
        tag = f"cue {number} ({entry.get('title', '?')})"
        if not writers:
            problems.append(f"{tag}: no composer recorded")
        elif problem := share_problem(writers, publishers):
            problems.append(f"{tag}: {problem}")
        if entry.get("isrc") and not valid_isrc(entry["isrc"]):
            problems.append(f"{tag}: ISRC {entry['isrc']!r} is malformed")
        if entry.get("iswc") and not valid_iswc(entry["iswc"]):
            problems.append(f"{tag}: ISWC {entry['iswc']!r} fails its check digit")
        rows.append({
            "cue": number, "title": entry.get("title", ""), "in": cue["in"], "out": cue["out"],
            "duration": mmss(cue_seconds(cue["in"], cue["out"], rate)),
            "usage": APRA[usage] if labels == "apra" else usage,
            "composers": "; ".join(party(p) for p in writers),
            "publishers": "; ".join(party(p) for p in publishers),
            "performer": entry.get("creator", ""), "isrc": entry.get("isrc", ""),
            "iswc": entry.get("iswc", ""), "library_or_source": entry.get("source_url", ""),
        })
    if project.get("spot_seconds"):
        last = max(ordered, key=lambda c: timecode_to_frames(c["out"], rate))
        span = cue_seconds(ordered[0]["in"], last["out"], rate)
        if span > float(project["spot_seconds"]) + 0.5:
            problems.append(f"music spans {span:.2f} s but spot_seconds is {project['spot_seconds']}")
    return rows, problems


def header(project: dict) -> list[tuple[str, str]]:
    return [(label, str(project.get(key, ""))) for label, key in (
        ("Production", "project"), ("Spot or episode", "spot_title"), ("Client or product", "product"),
        ("Production company", "production_company"), ("Duration (s)", "spot_seconds"),
        ("First air or publish date", "flight_start"), ("Ad identifier", "ad_id"),
        ("Frame rate", "frame_rate"))]


def csv_safe(value) -> str:
    """Stop spreadsheet programs from running a cell as a formula."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def render(rows: list[dict], project: dict, style: str) -> str:
    if style == "json":
        return json.dumps({"header": dict(header(project)), "cues": rows}, indent=2) + "\n"
    if style == "csv":
        stream = io.StringIO()
        writer = csv.writer(stream, lineterminator="\n")
        for label, value in header(project):
            writer.writerow([label, csv_safe(value)])
        writer.writerow([])
        writer.writerow(COLUMNS)
        writer.writerows([[csv_safe(row[c]) for c in COLUMNS] for row in rows])
        return stream.getvalue()
    def cell(value) -> str:
        return str(value).replace("|", "\\|") or "-"
    lines = ["# Music cue sheet", ""]
    lines += [f"- {label}: {value}" for label, value in header(project) if value]
    lines += ["", "| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    lines += ["| " + " | ".join(cell(row[c]) for c in COLUMNS) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ledger", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("--format", choices=("csv", "md", "json"), default="csv")
    parser.add_argument("--usage-labels", choices=("codes", "apra"), default="codes")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        project = load_json(args.project)
        rows, problems = build(load_ledger(args.ledger), project, args.usage_labels)
    except InputError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    text = render(rows, project, args.format)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="")
    else:
        sys.stdout.write(text)
    for problem in problems:
        print(f"check: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
