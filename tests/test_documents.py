import csv
import io
import json

import jsonschema
import pytest

import attribution
import cue_sheet
import licences
from conftest import ROOT
from ledger import InputError, load_json, load_ledger

ADVANCED = ROOT / "examples" / "advanced"


def test_non_drop_timecode():
    assert cue_sheet.timecode_to_frames("00:01:00:00", "25") == 1500
    assert cue_sheet.cue_seconds("00:00:00:00", "00:00:27:12", "25") == pytest.approx(27.48)
    # 23.976 non-drop: 24 frame numbers last 1.001 s
    assert cue_sheet.cue_seconds("00:00:00:00", "00:00:01:00", "23.976") == pytest.approx(1.001)


def test_drop_frame_known_answers():
    assert cue_sheet.timecode_to_frames("00:01:00;02", "29.97") == 1800
    assert cue_sheet.timecode_to_frames("00:10:00;00", "29.97") == 17982
    assert cue_sheet.timecode_to_frames("01:00:00;00", "29.97") == 107892
    assert cue_sheet.cue_seconds("00:00:00;00", "01:00:00;00", "29.97") == pytest.approx(3600, abs=0.01)
    assert cue_sheet.timecode_to_frames("00:01:00;04", "59.94") == 3600


@pytest.mark.parametrize("code,rate", [("00:01:00;00", "29.97"), ("00:00:00:25", "25"),
                                       ("00:00:00;00", "25"), ("0:00:01", "25"), ("00:00:01:00", "48")])
def test_bad_timecodes(code, rate):
    with pytest.raises(InputError):
        cue_sheet.timecode_to_frames(code, rate)


def test_durations_round_half_up():
    assert cue_sheet.mmss(27.5) == "0:28"
    assert cue_sheet.mmss(0.2) == "0:01"
    assert cue_sheet.mmss(125.0) == "2:05"


def test_identifiers():
    assert cue_sheet.valid_iswc("T-034.524.680-1")
    assert not cue_sheet.valid_iswc("T-034.524.680-2")
    assert cue_sheet.valid_iswc("T-000.000.001-0")
    assert cue_sheet.valid_isrc("AA-6Q7-20-00047")
    assert not cue_sheet.valid_isrc("AA-6Q7-20-0047")


def test_share_rules():
    one = [{"share": 100}]
    half = [{"share": 50}]
    assert cue_sheet.share_problem(one, one) is None
    assert cue_sheet.share_problem(half, half) is None
    assert cue_sheet.share_problem(one, []) is None
    assert cue_sheet.share_problem(half, []) is not None


def test_cue_sheet_round_trip():
    rows, problems = cue_sheet.build(load_ledger(ADVANCED / "ledger.json"), load_json(ADVANCED / "project.json"))
    assert problems == []
    text = cue_sheet.render(rows, load_json(ADVANCED / "project.json"), "csv")
    assert text == (ADVANCED / "cue_sheet.csv").read_text(encoding="utf-8")
    table = list(csv.reader(io.StringIO(text)))
    head = table.index(list(cue_sheet.COLUMNS))
    assert [r[1] for r in table[head + 1:]] == ["Lantern Drive", "Paper Harbour"]
    assert [r[4] for r in table[head + 1:]] == ["0:27", "0:03"]
    markdown = cue_sheet.render(rows, load_json(ADVANCED / "project.json"), "md")
    assert markdown == (ADVANCED / "cue_sheet.md").read_text(encoding="utf-8")


def test_apra_labels_and_formula_guard():
    rows, _ = cue_sheet.build(load_ledger(ADVANCED / "ledger.json"), load_json(ADVANCED / "project.json"), "apra")
    assert rows[0]["usage"] == "Background"
    assert cue_sheet.csv_safe("=HYPERLINK(1)").startswith("'")


def test_attribution():
    table = load_ledger(ADVANCED / "ledger.json")
    project = load_json(ADVANCED / "project.json")
    text = attribution.build(table, project)
    assert text + "\n" == (ADVANCED / "credits.txt").read_text(encoding="utf-8")
    for part in ('"Paper Harbour"', "Jon Ekeland", "https://example.org/artists/paper-harbour",
                 "CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/", "Changes:"):
        assert part in text
    assert "Lantern Drive" not in text
    assert "Lantern Drive" in attribution.build(table, project, courtesy=True)
    with pytest.raises(InputError):
        attribution.build(table, project, "endcard")
    table["trk-harbour"]["attribution_text"] = "Music <by> Jon"
    assert attribution.build(table, project, "line") == "Music <by> Jon"
    assert "&lt;by&gt;" in attribution.build(table, project, "html")
    table["trk-harbour"]["creator"] = ""
    with pytest.raises(InputError):
        attribution.build(table, project)


@pytest.mark.parametrize("path", ["templates/ledger.json", "examples/intermediate/ledger.json",
                                  "examples/advanced/ledger.json"])
def test_ledgers_match_the_schema(path):
    schema = load_json(ROOT / "templates" / "ledger.schema.json")
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(load_json(ROOT / path), schema)


def test_schema_ids_agree_with_the_rules():
    import re
    pattern = load_json(ROOT / "templates" / "ledger.schema.json")["$defs"]["entry"]["properties"][
        "licence"]["properties"]["id"]["pattern"]
    for licence_id in licences.CONTRACT_TYPES | licences.OTHER_TYPES | {"CC-BY-NC-SA-3.0"}:
        assert re.search(pattern, licence_id)


def test_template_project_and_brief_load():
    project = json.loads((ROOT / "templates" / "project.json").read_text(encoding="utf-8"))
    rows, problems = cue_sheet.build(load_ledger(ROOT / "templates" / "ledger.json"), project)
    assert rows[0]["duration"] == "0:30" and problems == []
    brief = load_json(ROOT / "templates" / "brief.json")
    assert [p[0] for p in brief["energy_arc"]] == sorted(p[0] for p in brief["energy_arc"])


def test_cues_longer_than_the_spot_are_reported():
    project = {**load_json(ADVANCED / "project.json"), "spot_seconds": 15}
    _, problems = cue_sheet.build(load_ledger(ADVANCED / "ledger.json"), project)
    assert problems == ["music spans 30.00 s but spot_seconds is 15"]


def test_change_note_keeps_its_capitals():
    table = load_ledger(ADVANCED / "ledger.json")
    table["trk-harbour"]["modifications"] = "Vocal by Ana Ruiz removed."
    text = attribution.build(table, load_json(ADVANCED / "project.json"), "line", courtesy=True)
    assert "Changes: Vocal by Ana Ruiz removed." in text
    assert "used under a production library licence" in text and "PRODUCTION-LIBRARY" not in text
