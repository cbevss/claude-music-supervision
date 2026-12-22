#!/usr/bin/env python3
"""Licence rules: what a recorded licence permits for a recorded use.

Pure functions, standard library only. `ledger.py` is the command-line front end.
The rules check what the ledger says; they cannot tell whether it is true, and
they are not legal advice.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys

CC_RE = re.compile(r"CC-(BY(?:-NC)?(?:-SA|-ND)?)-(1\.0|2\.0|2\.5|3\.0|4\.0)")
CONTRACT_TYPES = {"ROYALTY-FREE", "PRODUCTION-LIBRARY", "SYNC-DIRECT", "COMMISSION", "AI-GENERATED"}
OTHER_TYPES = {"CC0-1.0", "PUBLIC-DOMAIN"}
MEDIA = ("online-organic", "online-paid", "broadcast-tv", "broadcast-radio", "cinema",
         "in-store", "events", "apps-games", "internal")
ONLINE = {"online-organic", "online-paid"}
BLOCK, WARN, NOTE = "block", "warn", "note"


def parse_cc(licence_id: str):
    """Return (elements, version) for a CC licence id, else None."""
    found = CC_RE.fullmatch(licence_id or "")
    if not found:
        return None
    return set(found.group(1).split("-")), found.group(2)


def is_known(licence_id: str) -> bool:
    return bool(parse_cc(licence_id)) or licence_id in CONTRACT_TYPES | OTHER_TYPES


def cc_url(licence_id: str) -> str | None:
    if licence_id == "CC0-1.0":
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    parsed = parse_cc(licence_id)
    if not parsed:
        return None
    code = CC_RE.fullmatch(licence_id).group(1).lower()
    return f"https://creativecommons.org/licenses/{code}/{parsed[1]}/"


def licence_label(licence_id: str) -> str:
    if licence_id == "CC0-1.0":
        return "CC0 1.0"
    found = CC_RE.fullmatch(licence_id or "")
    return f"CC {found.group(1)} {found.group(2)}" if found else licence_id


def requires_credit(entry: dict) -> bool:
    licence = entry.get("licence", {})
    if parse_cc(licence.get("id", "")):
        return True  # every CC licence except CC0 carries BY
    return bool(entry.get("attribution_required"))


def parse_date(value) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        return None


def _finding(level: str, code: str, message: str) -> dict:
    return {"level": level, "code": code, "message": message}


def is_commercial(project: dict) -> bool:
    """A project is commercial unless it says otherwise and buys no media."""
    return bool(project.get("commercial", True)) or is_paid(project)


def is_paid(project: dict) -> bool:
    """Booking paid online media is paid advertising, whatever the flag says."""
    return bool(project.get("paid_advertising", project.get("commercial", True))) \
        or "online-paid" in project.get("media", [])


def _check_credit(entry: dict, project: dict) -> list[dict]:
    if requires_credit(entry) and not project.get("attribution_placements"):
        return [_finding(BLOCK, "credit", "attribution is required but the project declares no "
                         "attribution_placements (where the credit will appear)")]
    return []


def _check_identity(entry: dict) -> list[dict]:
    out = []
    for key in ("title", "creator", "source_url"):
        if not str(entry.get(key, "")).strip():
            out.append(_finding(BLOCK, "identity", f"'{key}' is empty; the track cannot be traced"))
    return out


def _check_evidence(entry: dict, required: bool) -> list[dict]:
    evidence = entry.get("licence", {}).get("evidence") or []
    good = [e for e in evidence if e.get("file") and parse_date(e.get("retrieved"))]
    if good:
        return []
    level = BLOCK if required else WARN
    return [_finding(level, "evidence",
                     "no saved licence evidence with a 'file' and a 'retrieved' date; "
                     "save the licence text, receipt or agreement before use")]


def _check_cc(entry: dict, project: dict, licence_id: str) -> list[dict]:
    elements, version = parse_cc(licence_id)
    out = []
    synced = project.get("synced_to_picture", True)
    edits = project.get("edits", True)
    if "NC" in elements and is_commercial(project):
        out.append(_finding(BLOCK, "nc", "NonCommercial licence on a commercial project; "
                            "get a separate licence from the rights holder or drop the track"))
    if "ND" in elements and (synced or edits):
        out.append(_finding(BLOCK, "nd", "NoDerivatives licence: music synched to moving image "
                            "(or edited) is adapted material, which may not be shared"))
    if "SA" in elements and (synced or edits) and not project.get("share_alike_accepted", False):
        out.append(_finding(BLOCK, "sa", "ShareAlike licence: the video made with it would have to be "
                            "released under the same licence; set share_alike_accepted only if the "
                            "client has agreed in writing"))
    if not entry.get("licence", {}).get("url"):
        out.append(_finding(NOTE, "licence-url", f"licence URL not recorded; using {cc_url(licence_id)}"))
    if version != "4.0":
        out.append(_finding(WARN, "old-version", f"version {version} terminates on any breach with no "
                            "30-day cure period and requires the title in the credit if supplied"))
    out += _check_evidence(entry, required=False)
    return out


def _check_public_domain(entry: dict, project: dict, today: dt.date) -> list[dict]:
    out = []
    rights = entry.get("rights", {})
    for layer in ("composition", "recording"):
        record = rights.get(layer, {})
        if record.get("status") not in ("public-domain", "licensed", "owned"):
            out.append(_finding(BLOCK, "pd-layer", f"{layer}: status must be public-domain, licensed or "
                                "owned; a public-domain tune does not clear a modern recording of it"))
        elif not record.get("basis"):
            out.append(_finding(BLOCK, "pd-basis", f"{layer}: record the basis (year, author death, "
                                "licence) for this status"))
    if any(rights.get(layer, {}).get("status") == "licensed" for layer in ("composition", "recording")):
        # One layer rests on a contract (typically a modern recording), so its grant must cover the use.
        return out + _check_contract(entry, project, "PUBLIC-DOMAIN", today)
    covered = entry.get("grant", {}).get("territories") or []
    if not project.get("territories"):
        out.append(_finding(BLOCK, "project-incomplete", "the project does not state territories, and "
                            "public-domain status differs by country"))
    elif "WW" not in covered and not set(project.get("territories", [])) <= set(covered):
        out.append(_finding(BLOCK, "territory", "public-domain status is not established for every "
                            "project territory (terms differ by country)"))
    out += _check_evidence(entry, required=False)
    return out


def _check_contract(entry: dict, project: dict, licence_id: str, today: dt.date) -> list[dict]:
    out = _check_evidence(entry, required=True)
    undeclared = [k for k in ("media", "territories") if not project.get(k)]
    if undeclared:
        out.append(_finding(BLOCK, "project-incomplete", "the project does not state " + " or ".join(undeclared)
                            + ", so the grant cannot be compared with the use"))
    grant = entry.get("grant") or {}
    needed = ["media", "territories", "end", "commercial_use", "paid_advertising", "edits_allowed"]
    if licence_id in ("ROYALTY-FREE", "PRODUCTION-LIBRARY"):
        needed.append("projects")
    missing = [k for k in needed if grant.get(k) in (None, "", [])]
    wrong = [k for k in ("commercial_use", "paid_advertising", "edits_allowed")
             if grant.get(k) not in (None, "") and not isinstance(grant[k], bool)]
    wrong += [k for k in ("media", "territories") if grant.get(k) and not isinstance(grant[k], list)]
    if grant.get("projects") and grant["projects"] != "any" and not isinstance(grant["projects"], list):
        wrong.append("projects")
    cap = grant.get("audience_cap")
    if cap is not None and (isinstance(cap, bool) or not isinstance(cap, int)):
        wrong.append("audience_cap")
    if wrong:
        return out + [_finding(BLOCK, "grant-type", "wrong JSON type for: " + ", ".join(wrong)
                               + "; use true/false, lists and whole numbers as in ledger.schema.json")]
    if missing:
        out.append(_finding(BLOCK, "grant-unstated", "grant does not state: " + ", ".join(missing)
                            + "; an unstated right is not a granted right"))
    if is_commercial(project) and grant.get("commercial_use") is False:
        out.append(_finding(BLOCK, "commercial", "licence does not permit commercial use"))
    if is_paid(project) and grant.get("paid_advertising") is False:
        out.append(_finding(BLOCK, "paid-ads", "licence does not permit paid advertising"))
    if project.get("edits", True) and grant.get("edits_allowed") is False:
        out.append(_finding(BLOCK, "edits", "licence does not permit editing the music"))
    for key, wanted, code in (("media", project.get("media", []), "media"),
                              ("territories", project.get("territories", []), "territory")):
        have = grant.get(key)
        if not have or (key == "territories" and "WW" in have):
            continue
        short = sorted(set(wanted) - set(have))
        if short:
            out.append(_finding(BLOCK, code, f"{key} not covered: {', '.join(short)}"))
    projects = grant.get("projects")
    if projects and projects != "any" and project.get("project") not in projects:
        out.append(_finding(BLOCK, "project", f"licence names {projects}, not {project.get('project')!r}"))
    end = grant.get("end")
    if end and end != "perpetual":
        ends, flight_end = parse_date(end), parse_date(project.get("flight_end"))
        if not ends:
            out.append(_finding(BLOCK, "term", f"grant end {end!r} is not YYYY-MM-DD or 'perpetual'"))
        elif ends < today:
            out.append(_finding(BLOCK, "expired", f"licence expired on {end}"))
        elif not flight_end:
            out.append(_finding(BLOCK, "term", f"licence ends {end} but the project has no flight_end"))
        elif ends < flight_end:
            out.append(_finding(BLOCK, "term", f"licence ends {end}, before the flight ends {flight_end}"))
        elif (ends - flight_end).days < 90:
            out.append(_finding(WARN, "renewal", f"licence ends {end}, within 90 days of the flight end; "
                                "diary the takedown or renewal"))
    start, flight_start = parse_date(grant.get("start")), parse_date(project.get("flight_start"))
    if start and flight_start and start > flight_start:
        out.append(_finding(BLOCK, "term", f"licence starts {start}, after the flight starts {flight_start}"))
    if cap is not None:
        audience = project.get("audience")
        if audience is None:
            out.append(_finding(BLOCK, "audience", f"licence caps audience at {cap:,}; record the "
                                "project's intended audience"))
        elif audience > cap:
            out.append(_finding(BLOCK, "audience", f"intended audience {audience:,} exceeds the cap {cap:,}"))
    if licence_id == "SYNC-DIRECT":
        rights = entry.get("rights", {})
        for layer in ("composition", "recording"):
            record = rights.get(layer, {})
            if not record.get("licensor") or record.get("status") not in ("licensed", "owned"):
                out.append(_finding(BLOCK, "half-cleared", f"{layer}: needs a licensor and status "
                                    "'licensed'; a sync licence without the master (or the reverse) "
                                    "clears nothing"))
    if licence_id == "COMMISSION":
        for layer in ("composition", "recording"):
            record = entry.get("rights", {}).get(layer, {})
            if record.get("status") not in ("licensed", "owned") or not (record.get("licensor") or record.get("basis")):
                out.append(_finding(BLOCK, "commission-rights", f"{layer}: needs status 'owned' or 'licensed' and "
                                    "the basis (contract clause) or licensor; paying the composer does not by "
                                    "itself transfer copyright"))
    if licence_id == "AI-GENERATED":
        out.append(_finding(WARN, "ai", "generated audio may carry no copyright of its own, so no "
                            "exclusivity; check it against the service terms and for resemblance"))
    return out


def evaluate(entry: dict, project: dict, today: dt.date | None = None) -> list[dict]:
    """Return findings for one ledger entry used in one project."""
    today = today or dt.date.today()
    licence_id = entry.get("licence", {}).get("id", "")
    out = _check_identity(entry)
    if not is_known(licence_id):
        out.append(_finding(BLOCK, "unknown-licence", f"licence id {licence_id!r} is not recognised; "
                            "unknown terms are treated as no permission"))
        return out
    unknown_media = sorted(set(project.get("media", [])) - set(MEDIA))
    if unknown_media:
        out.append(_finding(BLOCK, "vocabulary", f"unknown media: {unknown_media}; use {list(MEDIA)}"))
    if parse_cc(licence_id):
        out += _check_cc(entry, project, licence_id)
    elif licence_id == "PUBLIC-DOMAIN":
        out += _check_public_domain(entry, project, today)
    elif licence_id == "CC0-1.0":
        out += _check_evidence(entry, required=False)
        out.append(_finding(NOTE, "cc0", "CC0 gives no warranty that the uploader owned the work and "
                            "clears no third-party, trademark or publicity rights"))
    else:
        out += _check_contract(entry, project, licence_id, today)
    out += _check_credit(entry, project)
    if set(project.get("media", [])) & ONLINE and entry.get("content_id", "unknown") != "no":
        out.append(_finding(WARN, "content-id", "track may be registered with Content ID; keep the "
                            "evidence ready and clear the channel with the licensor before upload"))
    return out


def verdict(findings: list[dict]) -> str:
    levels = {f["level"] for f in findings}
    return "BLOCKED" if BLOCK in levels else "REVIEW" if WARN in levels else "CLEAR"


def main() -> int:
    parser = argparse.ArgumentParser(description="List recognised licence ids and what they imply.")
    parser.add_argument("licence_id", nargs="?", help="for example CC-BY-4.0")
    args = parser.parse_args()
    if not args.licence_id:
        print("CC0-1.0, PUBLIC-DOMAIN, CC-BY[-NC][-SA|-ND]-<version>, " + ", ".join(sorted(CONTRACT_TYPES)))
        return 0
    if not is_known(args.licence_id):
        print(f"unrecognised licence id: {args.licence_id}", file=sys.stderr)
        return 1
    print(licence_label(args.licence_id), cc_url(args.licence_id) or "(terms are in the contract)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
