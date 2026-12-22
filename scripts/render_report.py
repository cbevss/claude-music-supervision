#!/usr/bin/env python3
"""Draw PNG reports: candidate energy curves against the brief, or the licence matrix.

    python render_report.py ranking BRIEF.json PROFILES.json RANKING.json --out ranking.png
    python render_report.py matrix --out matrix.png

Needs matplotlib.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import licences  # noqa: E402
from ledger import InputError, load_json  # noqa: E402
from rank_candidates import interpolate  # noqa: E402

COLOURS = {"CLEAR": "#2e7d5b", "REVIEW": "#b7791f", "BLOCKED": "#b23a48"}
SCENARIOS = (
    ("Paid advert\n(video)", {"commercial": True, "synced_to_picture": True, "edits": True}),
    ("Non-commercial\nvideo", {"commercial": False, "synced_to_picture": True, "edits": True}),
    ("Commercial audio only,\nunedited", {"commercial": True, "synced_to_picture": False, "edits": False}),
)
MATRIX_IDS = ("CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-ND-4.0", "CC-BY-NC-4.0",
              "CC-BY-NC-SA-4.0", "CC-BY-NC-ND-4.0")


def matrix_rows() -> list[tuple[str, list[str]]]:
    """Verdicts from the ledger rules with evidence saved and a credit placement declared."""
    rows = []
    for licence_id in MATRIX_IDS:
        entry = {"title": "t", "creator": "c", "source_url": "https://example.org/t", "content_id": "no",
                 "licence": {"id": licence_id, "url": licences.cc_url(licence_id),
                             "evidence": [{"file": "page.pdf", "retrieved": "2026-01-01"}]}}
        cells = []
        for _, settings in SCENARIOS:
            project = {**settings, "media": [], "territories": ["GB"], "attribution_placements": ["x"]}
            cells.append(licences.verdict(licences.evaluate(entry, project)))
        rows.append((licences.licence_label(licence_id), cells))
    return rows


def pyplot():
    try:
        import matplotlib
    except ImportError:
        raise SystemExit("render_report needs matplotlib: python -m pip install matplotlib") from None
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def draw_matrix(out: Path) -> None:
    plt = pyplot()
    rows = matrix_rows()
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=120)
    for y, (label, cells) in enumerate(rows):
        ax.text(-0.05, y + 0.5, label, ha="right", va="center", fontsize=10)
        for x, cell in enumerate(cells):
            ax.add_patch(plt.Rectangle((x, y), 0.97, 0.92, color=COLOURS[cell]))
            ax.text(x + 0.485, y + 0.46, cell.lower(), ha="center", va="center", color="white", fontsize=10)
    for x, (name, _) in enumerate(SCENARIOS):
        ax.text(x + 0.485, -0.15, name, ha="center", va="bottom", fontsize=9)
    ax.set_xlim(-0.9, len(SCENARIOS))
    ax.set_ylim(len(rows), -1.1)
    ax.axis("off")
    fig.text(0.5, 0.02, "Licence gate as implemented in licences.py. ShareAlike assumes the client has not "
             "agreed to it. Not legal advice.", ha="center", fontsize=8, color="#444444")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(out)
    plt.close(fig)


def draw_ranking(brief: dict, profiles: list, ranking: dict, out: Path) -> None:
    plt = pyplot()
    by_file = {p["file"]: p for p in profiles}
    shown = [r for r in ranking["ranked"] + ranking["excluded"] if r["file"] in by_file]
    if not shown:
        raise InputError("no track in the ranking has a profile; pass the profiles it was made from")
    fig, axes = plt.subplots(len(shown), 1, figsize=(8, 1.7 * len(shown) + 0.5), dpi=115, sharex=True)
    axes = [axes] if len(shown) == 1 else list(axes)
    spot = float(brief["spot_seconds"])
    for ax, row in zip(axes, shown):
        profile = by_file[row["file"]]
        hop = profile["energy_hop_s"]
        times = [i * hop for i in range(len(profile["energy"]))]
        ax.fill_between(times, profile["energy"], color="#9aa5b8", linewidth=0)
        ax.axvline(profile["intro_s"], color="#333333", linestyle=":", linewidth=1.2)
        if "score" in row:
            start = row["start_s"]
            ax.axvspan(start, start + spot, color="#5AD8A6", alpha=0.18)
            if brief.get("energy_arc"):
                xs = [start + spot * i / 100 for i in range(101)]
                ax.plot(xs, [interpolate(brief["energy_arc"], i / 100) for i in range(101)], color="#0b6e4f")
            key = profile["key"]
            title = (f"{row['file']}: score {row['score']}, {profile['tempo_bpm']:.1f} BPM, "
                     f"{key['tonic']} {key['mode']}, in at {start:.1f} s, licence {row['licence']}")
            ax.set_title(title, fontsize=9, loc="left")
        else:
            ax.set_title(f"{row['file']}: excluded, {row['reason']}", fontsize=9, loc="left",
                         color=COLOURS["BLOCKED"])
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0, 1])
        ax.tick_params(labelsize=8)
    axes[-1].set_xlabel("seconds (dotted: detected intro end; green: chosen window and brief's energy arc)",
                        fontsize=8)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("ranking", help="energy curves with the chosen windows")
    one.add_argument("brief", type=Path)
    one.add_argument("profiles", type=Path)
    one.add_argument("ranking", type=Path, help="JSON written by rank_candidates.py --out")
    one.add_argument("--out", type=Path, required=True)
    two = sub.add_parser("matrix", help="CC licences against three kinds of use")
    two.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        if args.command == "matrix":
            draw_matrix(args.out)
        else:
            draw_ranking(load_json(args.brief), load_json(args.profiles)["profiles"],
                         load_json(args.ranking), args.out)
    except InputError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(f"wrote {args.out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
