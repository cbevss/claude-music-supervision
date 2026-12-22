#!/usr/bin/env python3
"""Build credit text for the tracks a project uses (title, author, source, licence).

    python attribution.py LEDGER.json PROJECT.json [--format description|line|html|endcard]

CC0 and public-domain tracks need no credit and are left out unless --courtesy is
given. An entry's 'attribution_text' (a wording the licensor dictates) is used
verbatim. Exit status 1 if a required field is missing.
"""
from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import licences  # noqa: E402
from ledger import InputError, load_json, load_ledger  # noqa: E402


# Reader-facing wording for licences that are not Creative Commons.
PLAIN = {"PUBLIC-DOMAIN": "public domain", "ROYALTY-FREE": "a royalty-free licence",
         "PRODUCTION-LIBRARY": "a production library licence", "SYNC-DIRECT": "licence from the rights holders",
         "COMMISSION": "commission", "AI-GENERATED": "the generation service's terms"}


def change_note(entry: dict, project: dict) -> str:
    """CC 4.0 3(a)(1)(B): say whether the material was modified."""
    if entry.get("modifications"):
        return str(entry["modifications"]).rstrip(".")
    parts = []
    if project.get("edits", True):
        parts.append("edited for length")
    if project.get("synced_to_picture", True):
        parts.append("synchronised to video")
    return " and ".join(parts)


def parts_for(entry: dict, project: dict) -> dict:
    licence_id = entry.get("licence", {}).get("id", "")
    missing = [k for k in ("title", "creator", "source_url") if not str(entry.get(k, "")).strip()]
    if missing:
        raise InputError(f"{entry.get('id')}: missing {', '.join(missing)}")
    return {
        "title": entry["title"],
        "creator": entry["creator"],
        "source_url": entry["source_url"],
        "licence": PLAIN.get(licence_id) or licences.licence_label(licence_id),
        "joiner": "released under" if licence_id == "CC0-1.0" else
                  "licensed under" if licences.parse_cc(licence_id) else "used as" if
                  licence_id == "PUBLIC-DOMAIN" else "used under",
        "licence_url": entry.get("licence", {}).get("url") or licences.cc_url(licence_id) or "",
        "notice": entry.get("copyright_notice", ""),
        "warranty": entry.get("disclaimer_notice", ""),
        "changes": change_note(entry, project) if licences.parse_cc(licence_id) else "",
        "verbatim": entry.get("attribution_text", ""),
    }


def as_line(p: dict) -> str:
    if p["verbatim"]:
        return p["verbatim"]
    licence = f"{p['licence']} ({p['licence_url']})" if p["licence_url"] else p["licence"]
    text = f'"{p["title"]}" by {p["creator"]} ({p["source_url"]}), {p["joiner"]} {licence}.'
    for extra in (p["notice"], p["warranty"]):
        if extra:
            text += f" {extra.rstrip('.')}."
    if p["changes"]:
        text += f" Changes: {p['changes']}."
    return text


def as_html(p: dict) -> str:
    esc = html.escape
    if p["verbatim"]:
        return f"<p>{esc(p['verbatim'])}</p>"
    licence = (f'<a rel="license" href="{esc(p["licence_url"])}">{esc(p["licence"])}</a>'
               if p["licence_url"] else esc(p["licence"]))
    tail = "".join(f" {esc(x.rstrip('.'))}." for x in (p["notice"], p["warranty"]) if x)
    if p["changes"]:
        tail += f" Changes: {esc(p['changes'])}."
    return (f'<p><a href="{esc(p["source_url"])}">{esc(p["title"])}</a> by {esc(p["creator"])}, '
            f"{p['joiner']} {licence}.{tail}</p>")


def build(table: dict, project: dict, style: str = "description", courtesy: bool = False,
          full_url: str = "") -> str:
    chosen = []
    for key in dict.fromkeys(c.get("track_id") for c in project.get("cues", [])):
        if key not in table:
            raise InputError(f"{key}: used in the cut but not in the ledger")
        entry = table[key]
        if licences.requires_credit(entry) or courtesy:
            chosen.append(parts_for(entry, project))
    if not chosen:
        return ""
    if style == "html":
        return "\n".join(as_html(p) for p in chosen)
    if style == "line":
        return "\n".join(as_line(p) for p in chosen)
    if style == "endcard":
        if not full_url:
            raise InputError("an end card is too short to carry the licence links; pass --full-url "
                             "with the page that holds the full credit")
        cards = [p["verbatim"] or f'Music: "{p["title"]}" by {p["creator"]}, {p["licence"]}' for p in chosen]
        return "\n".join(cards + [f"Full credits: {full_url}"])
    return "Music\n" + "\n".join(as_line(p) for p in chosen)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ledger", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("--format", choices=("description", "line", "html", "endcard"), default="description")
    parser.add_argument("--courtesy", action="store_true", help="also credit tracks that do not require it")
    parser.add_argument("--full-url", default="", help="page with the full credit (required for endcard)")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        text = build(load_ledger(args.ledger), load_json(args.project), args.format,
                     args.courtesy, args.full_url)
    except InputError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 1
    if not text:
        print("no credit required for the tracks in this cut", file=sys.stderr)
        return 0
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
