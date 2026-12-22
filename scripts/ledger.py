#!/usr/bin/env python3
"""Check a licence ledger against one project and block unusable tracks.

    python ledger.py LEDGER.json PROJECT.json [--all] [--require-files] [--json]

Only tracks that appear in the project's cues are checked unless --all is given.
Exit status: 0 nothing blocked, 1 at least one track blocked (or, with --strict,
any warning), 2 the input could not be read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import licences  # noqa: E402


class InputError(Exception):
    """A file is missing or does not have the expected shape."""


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as problem:
        raise InputError(f"cannot read {path}: {problem.strerror}") from None
    except ValueError as problem:
        raise InputError(f"{path} is not valid JSON: {problem}") from None
    if not isinstance(data, dict):
        raise InputError(f"{path}: the top level must be an object")
    return data


def load_ledger(path: Path) -> dict[str, dict]:
    entries = load_json(path).get("entries")
    if not isinstance(entries, list):
        raise InputError(f"{path}: 'entries' must be a list")
    table: dict[str, dict] = {}
    for entry in entries:
        key = entry.get("id") if isinstance(entry, dict) else None
        if not key:
            raise InputError(f"{path}: every entry needs an 'id'")
        if key in table:
            raise InputError(f"{path}: duplicate id {key!r}")
        for field in ("licence", "grant", "rights"):
            if field in entry and not isinstance(entry[field], dict):
                raise InputError(f"{path}: {key}: '{field}' must be an object")
        for name, items in (("licence.evidence", entry.get("licence", {}).get("evidence")),
                            ("writers", entry.get("writers")), ("publishers", entry.get("publishers"))):
            if items and not (isinstance(items, list) and all(isinstance(i, dict) for i in items)):
                raise InputError(f"{path}: {key}: '{name}' must be a list of objects")
        table[key] = entry
    return table


def check_files(entry: dict, base: Path) -> list[dict]:
    """Confirm that recorded evidence files exist and, if hashed, are unchanged."""
    out = []
    for item in entry.get("licence", {}).get("evidence") or []:
        name = item.get("file")
        if not name:
            continue
        path = base / name
        if not path.is_file():
            out.append({"level": "block", "code": "evidence-missing", "message": f"{name} not found"})
        elif item.get("sha256") and hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            out.append({"level": "block", "code": "evidence-changed",
                        "message": f"{name} no longer matches its recorded sha256"})
    return out


def check_project(table: dict, project: dict, every: bool = False,
                  files_base: Path | None = None, today: dt.date | None = None) -> list[dict]:
    used = list(table) if every else list(dict.fromkeys(c.get("track_id") for c in project.get("cues", [])))
    if not used:
        raise InputError("the project has no cues; add them or pass --all")
    report = []
    for key in used:
        entry = table.get(key)
        if entry is None:
            findings = [{"level": "block", "code": "not-in-ledger",
                         "message": "used in the cut but has no ledger entry"}]
            title, licence_id = "?", "?"
        else:
            findings = licences.evaluate(entry, project, today)
            if files_base is not None:
                findings += check_files(entry, files_base)
            title, licence_id = entry.get("title", "?"), entry.get("licence", {}).get("id", "?")
        report.append({"id": key, "title": title, "licence": licence_id,
                       "verdict": licences.verdict(findings), "findings": findings})
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ledger", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("--all", action="store_true", help="check every ledger entry, not only cued ones")
    parser.add_argument("--require-files", action="store_true",
                        help="evidence files must exist relative to the ledger and match their sha256")
    parser.add_argument("--today", help="evaluate expiry as of this date (YYYY-MM-DD)")
    parser.add_argument("--strict", action="store_true", help="warnings also fail")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    today = None
    if args.today:
        today = licences.parse_date(args.today)
        if today is None:
            parser.error("--today must be YYYY-MM-DD")
    try:
        report = check_project(load_ledger(args.ledger), load_json(args.project), args.all,
                               args.ledger.parent if args.require_files else None, today)
    except InputError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    blocked = [r for r in report if r["verdict"] == "BLOCKED"]
    if args.json:
        print(json.dumps({"tracks": report, "blocked": len(blocked)}, indent=2))
    else:
        for row in report:
            print(f"{row['verdict']:<8} {row['id']}  {row['title']}  [{row['licence']}]")
            for finding in row["findings"]:
                print(f"         {finding['level']:<5} {finding['code']}: {finding['message']}")
        print(f"{len(blocked)} of {len(report)} track(s) blocked. This checks the record, not the truth of it; "
              "it is not legal advice.")
    if blocked or (args.strict and any(r["verdict"] != "CLEAR" for r in report)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
