import copy
import datetime as dt
import hashlib
import json

import pytest

import ledger
import licences
from conftest import ROOT

TODAY = dt.date(2026, 12, 22)
AD = {"project": "Spot", "commercial": True, "paid_advertising": True, "synced_to_picture": True,
      "edits": True, "media": ["online-paid"], "territories": ["GB"], "flight_start": "2027-01-10",
      "flight_end": "2027-03-10", "attribution_placements": ["video-description"]}


def cc(licence_id):
    return {"id": "a", "title": "T", "creator": "C", "source_url": "https://example.org/t", "content_id": "no",
            "licence": {"id": licence_id, "url": licences.cc_url(licence_id),
                        "evidence": [{"file": "p.pdf", "retrieved": "2026-12-01"}]}}


def library(**grant):
    entry = cc("PRODUCTION-LIBRARY")
    entry["grant"] = {"media": ["online-paid"], "territories": ["GB"], "end": "perpetual", "commercial_use": True,
                      "paid_advertising": True, "edits_allowed": True, "projects": ["Spot"], **grant}
    return entry


def codes(entry, project=AD, level="block"):
    return {f["code"] for f in licences.evaluate(entry, project, TODAY) if f["level"] == level}


@pytest.mark.parametrize("licence_id,expected", [
    ("CC0-1.0", set()), ("CC-BY-4.0", set()), ("CC-BY-SA-4.0", {"sa"}), ("CC-BY-ND-4.0", {"nd"}),
    ("CC-BY-NC-4.0", {"nc"}), ("CC-BY-NC-SA-4.0", {"nc", "sa"}), ("CC-BY-NC-ND-4.0", {"nc", "nd"}),
    ("CC-BY-NC-3.0", {"nc"}),
])
def test_cc_matrix_for_an_advert(licence_id, expected):
    assert codes(cc(licence_id)) == expected


def test_nd_blocks_sync_even_when_not_commercial():
    assert "nd" in codes(cc("CC-BY-ND-4.0"), {**AD, "commercial": False})


def test_share_alike_needs_explicit_acceptance():
    assert codes(cc("CC-BY-SA-4.0"), {**AD, "share_alike_accepted": True}) == set()


def test_by_needs_a_place_for_the_credit():
    assert codes(cc("CC-BY-4.0"), {**AD, "attribution_placements": []}) == {"credit"}
    assert codes(cc("CC0-1.0"), {**AD, "attribution_placements": []}) == set()


def test_old_cc_versions_warn():
    assert "old-version" in codes(cc("CC-BY-3.0"), level="warn")


@pytest.mark.parametrize("licence_id", ["", "Free", "CC-BY", "royalty free"])
def test_unknown_terms_are_blocked(licence_id):
    entry = cc("CC0-1.0")
    entry["licence"]["id"] = licence_id
    assert "unknown-licence" in codes(entry)


def test_contract_licence_clean():
    assert codes(library()) == set()


@pytest.mark.parametrize("grant,project,code", [
    ({"media": ["online-organic"]}, {}, "media"),
    ({"territories": ["IE"]}, {}, "territory"),
    ({"projects": ["Other"]}, {}, "project"),
    ({"paid_advertising": False}, {}, "paid-ads"),
    ({"commercial_use": False}, {}, "commercial"),
    ({"edits_allowed": False}, {}, "edits"),
    ({"end": "2026-12-01"}, {}, "expired"),
    ({"end": "2027-02-01"}, {}, "term"),
    ({"start": "2027-02-01"}, {}, "term"),
    ({"audience_cap": 1_000_000}, {"audience": 4_000_000}, "audience"),
    ({"audience_cap": 1_000_000}, {}, "audience"),
    ({"media": None}, {}, "grant-unstated"),
])
def test_contract_licence_blocks(grant, project, code):
    assert code in codes(library(**grant), {**AD, **project})


def test_contract_without_evidence_is_blocked():
    entry = library()
    entry["licence"]["evidence"] = []
    assert "evidence" in codes(entry)


def test_worldwide_covers_any_territory_and_near_expiry_warns():
    entry = library(territories=["WW"], end="2027-04-01")
    assert codes(entry) == set()
    assert "renewal" in codes(entry, level="warn")


def test_sync_needs_both_copyrights():
    entry = library()
    entry["licence"]["id"] = "SYNC-DIRECT"
    entry["rights"] = {"composition": {"status": "licensed", "licensor": "P"},
                       "recording": {"status": "uncleared", "licensor": "L"}}
    assert "half-cleared" in codes(entry)
    entry["rights"]["recording"]["status"] = "licensed"
    assert codes(entry) == set()


def test_public_domain_tune_does_not_clear_the_recording():
    entry = cc("PUBLIC-DOMAIN")
    entry["rights"] = {"composition": {"status": "public-domain", "basis": "published 1925"}}
    entry["grant"] = {"territories": ["GB"]}
    assert "pd-layer" in codes(entry)


def test_content_id_warning_only_online():
    entry = copy.deepcopy(cc("CC-BY-4.0"))
    entry["content_id"] = "unknown"
    assert "content-id" in codes(entry, level="warn")
    assert "content-id" not in codes(entry, {**AD, "media": ["cinema"]}, level="warn")


def test_cc_urls():
    assert licences.cc_url("CC-BY-NC-SA-3.0") == "https://creativecommons.org/licenses/by-nc-sa/3.0/"
    assert licences.licence_label("CC0-1.0") == "CC0 1.0"


def test_missing_ledger_entry_and_changed_evidence(tmp_path):
    report = ledger.check_project({}, {**AD, "cues": [{"track_id": "ghost"}]}, today=TODAY)
    assert report[0]["verdict"] == "BLOCKED"
    (tmp_path / "p.pdf").write_bytes(b"original")
    entry = library()
    entry["licence"]["evidence"][0]["sha256"] = hashlib.sha256(b"original").hexdigest()
    assert ledger.check_files(entry, tmp_path) == []
    (tmp_path / "p.pdf").write_bytes(b"edited")
    assert ledger.check_files(entry, tmp_path)[0]["code"] == "evidence-changed"


def test_cli_exit_codes(capsys):
    base = ROOT / "examples" / "advanced"
    args = [str(base / "ledger.json"), str(base / "project.json"), "--require-files", "--today", "2026-12-22"]
    assert ledger.main(args) == 0
    args[1] = str(base / "project-widened.json")
    assert ledger.main(args) == 1
    assert "media not covered: cinema" in capsys.readouterr().out
    assert ledger.main([str(base / "absent.json"), args[1]]) == 2


def test_duplicate_ids_rejected(tmp_path):
    path = tmp_path / "l.json"
    path.write_text(json.dumps({"entries": [{"id": "a"}, {"id": "a"}]}), encoding="utf-8")
    with pytest.raises(ledger.InputError):
        ledger.load_ledger(path)


def test_project_without_media_cannot_clear_a_contract_licence():
    assert "project-incomplete" in codes(library(), {**AD, "media": []})
    assert "paid-ads" in codes(library(paid_advertising=False),
                               {k: v for k, v in AD.items() if k != "paid_advertising"})


def test_malformed_ledger_is_an_input_error(tmp_path):
    path = tmp_path / "l.json"
    path.write_text(json.dumps({"entries": [{"id": "a", "licence": "CC-BY-4.0"}]}), encoding="utf-8")
    with pytest.raises(ledger.InputError):
        ledger.load_ledger(path)


@pytest.mark.parametrize("grant", [{"paid_advertising": "no"}, {"edits_allowed": "false"}, {"territories": "WW"},
                                   {"projects": "Spot 2"}, {"audience_cap": "1000000"}])
def test_text_in_place_of_a_typed_right_never_clears(grant):
    assert "grant-type" in codes(library(**grant))


def test_paid_media_is_commercial_whatever_the_flag_says():
    charity = {**AD, "commercial": False, "paid_advertising": False}
    assert "nc" in codes(cc("CC-BY-NC-4.0"), charity)
    assert "nc" not in codes(cc("CC-BY-NC-4.0"), {**charity, "media": ["online-organic"]})
    assert "paid-ads" in codes(library(paid_advertising=False), charity)


def test_required_credit_applies_to_contract_licences():
    entry = {**library(), "attribution_required": True}
    assert codes(entry, {**AD, "attribution_placements": []}) == {"credit"}


def test_commission_needs_a_basis_for_both_layers():
    entry = library()
    entry["licence"]["id"] = "COMMISSION"
    assert "commission-rights" in codes(entry)
    entry["rights"] = {k: {"status": "owned", "basis": "agreement clause 4"} for k in ("composition", "recording")}
    assert codes(entry) == set()


def test_licensed_recording_of_a_public_domain_tune_is_checked_as_a_contract():
    entry = library(media=["online-organic"], end="2027-02-01")
    entry["licence"]["id"] = "PUBLIC-DOMAIN"
    entry["rights"] = {"composition": {"status": "public-domain", "basis": "author died 1925"},
                       "recording": {"status": "licensed", "basis": "library certificate"}}
    assert codes(entry) == {"media", "term"}


def test_public_domain_needs_project_territories():
    entry = cc("PUBLIC-DOMAIN")
    entry["rights"] = {k: {"status": "public-domain", "basis": "1920"} for k in ("composition", "recording")}
    entry["grant"] = {"territories": ["GB"]}
    assert codes(entry) == set()
    assert codes(entry, {**AD, "territories": []}) == {"project-incomplete"}


def test_cc_versions_that_do_not_exist_are_unknown():
    assert not licences.is_known("CC-BY-5.0") and licences.is_known("CC-BY-2.5")
