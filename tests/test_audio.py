import json
import subprocess
import sys

import pytest

import make_test_tracks
import profile_track
import rank_candidates
from conftest import ROOT
from ledger import load_json, load_ledger

np = pytest.importorskip("numpy")


def test_key_profiles_recover_every_key():
    for mode, shape in (("major", profile_track.MAJOR), ("minor", profile_track.MINOR)):
        for tonic in range(12):
            found = profile_track.estimate_key(np.roll(shape, tonic))
            assert (found["tonic"], found["mode"]) == (profile_track.NOTES[tonic], mode)
    assert profile_track.estimate_key(np.ones(12))["confidence"] == "none"


def test_energy_curve_scale():
    curve = profile_track.energy_curve([-10.0] * 20 + [-22.0, -40.0])
    assert curve[0] == 1.0 and curve[-2] == pytest.approx(0.5) and curve[-1] == 0.0


def test_tempo_fit_beats_lag_quantisation():
    beats = [round(i * 0.5 * 22050 / 512) * 512 / 22050 for i in range(64)]
    bpm, spread = profile_track.tempo_from_beats(beats, 117.45)
    assert bpm == pytest.approx(120.0, abs=0.1) and spread < 0.05
    # a dropped beat must not halve the estimate
    bpm, _ = profile_track.tempo_from_beats(beats[:10] + beats[11:], 117.45)
    assert bpm == pytest.approx(120.0, abs=0.1)


def test_intro_on_a_synthetic_step():
    sr = 1000
    quiet, loud = 0.1 * np.ones(8 * sr), np.ones(24 * sr)
    grid = [i * 0.5 for i in range(64)]
    assert profile_track.intro_seconds(np.concatenate([quiet, loud]), sr, grid) == 8.0
    assert profile_track.intro_seconds(loud, sr, grid[:48]) == 0.0


def test_tempo_score():
    assert rank_candidates.tempo_score(103, 100, 6, True) == (1.0, 103)
    assert rank_candidates.tempo_score(200, 100, 6, True) == (0.85, 100)
    assert rank_candidates.tempo_score(200, 100, 6, False)[0] == 0.0
    assert rank_candidates.tempo_score(112, 100, 6, False)[0] == pytest.approx(0.5)


def test_window_search_finds_the_build():
    energy = [0.2] * 40 + [i / 40 for i in range(8, 40)] + [1.0] * 20
    profile = {"energy": energy, "energy_hop_s": 0.5, "duration_s": len(energy) / 2, "beat_times_s": []}
    start, rmse = rank_candidates.best_window(profile, 16.0, [[0, 0.2], [1, 1.0]])
    assert 18.0 <= start <= 22.0 and rmse < 0.05


def test_intermediate_ranking_from_stored_profiles():
    base = ROOT / "examples" / "intermediate"
    result = rank_candidates.rank(load_json(base / "brief.json"),
                                  load_json(base / "profiles.json")["profiles"],
                                  load_ledger(base / "ledger.json"), load_json(base / "project.json"))
    assert [r["file"] for r in result["ranked"]] == ["lantern_drive.wav", "paper_harbour.wav"]
    assert {r["file"] for r in result["excluded"]} == {"copper_sprint.wav", "glass_orchard.wav"}


@pytest.mark.parametrize("bpm,key,mode,intro_bars", [(100, "D", "major", 2), (84, "A", "minor", 4),
                                                     (128, "F", "major", 4)])
def test_profiler_against_known_tracks(tmp_path, bpm, key, mode, intro_bars):
    pytest.importorskip("librosa")
    path = tmp_path / "t.wav"
    make_test_tracks.write_wav(path, make_test_tracks.synthesise(bpm, key, mode, intro_bars, 16))
    found = profile_track.profile(path)
    assert found["tempo_bpm"] == pytest.approx(bpm, abs=0.5)
    assert (found["key"]["tonic"], found["key"]["mode"]) == (key, mode)
    assert found["intro_s"] == pytest.approx(intro_bars * 240 / bpm, abs=60 / bpm + 0.05)
    assert found["duration_s"] == pytest.approx(16 * 240 / bpm, abs=0.05)


def test_generator_is_deterministic_and_writes_truth(tmp_path):
    a = make_test_tracks.synthesise(120, "C", "major", 1, 4)
    assert np.array_equal(a, make_test_tracks.synthesise(120, "C", "major", 1, 4))
    assert make_test_tracks.main(["--out", str(tmp_path), "--bpm", "120", "--bars", "4"]) == 0
    assert json.loads((tmp_path / "ground_truth.json").read_text())["custom.wav"]["duration_s"] == 8.0


def test_report_images(tmp_path):
    pytest.importorskip("matplotlib")
    import render_report
    out = tmp_path / "m.png"
    assert render_report.main(["matrix", "--out", str(out)]) == 0
    assert out.read_bytes().startswith(b"\x89PNG")
    rows = dict(render_report.matrix_rows())
    assert rows["CC BY-ND 4.0"] == ["BLOCKED", "BLOCKED", "CLEAR"]
    assert rows["CC BY-SA 4.0"] == ["BLOCKED", "BLOCKED", "CLEAR"]


@pytest.mark.parametrize("script", sorted(p.name for p in (ROOT / "scripts").glob("*.py")))
def test_help_exits_zero(script):
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"], capture_output=True)
    assert done.returncode == 0, done.stderr.decode()


def test_profiler_sweep(tmp_path):
    pytest.importorskip("librosa")
    tempo = key = intro = 0
    for i in range(24):
        bpm, name = 70 + round(104 * i / 23, 1), make_test_tracks.NOTES[i * 5 % 12]
        mode, bars = ("major", "minor")[i % 2], i % 4 + 1
        path = tmp_path / f"{i}.wav"
        make_test_tracks.write_wav(path, make_test_tracks.synthesise(bpm, name, mode, bars, 16))
        found = profile_track.profile(path)
        tempo += abs(found["tempo_bpm"] - bpm) <= 0.5
        key += (found["key"]["tonic"], found["key"]["mode"]) == (name, mode)
        intro += abs(found["intro_s"] - bars * 240 / bpm) <= 60 / bpm + 0.05
    # The parallel key is a near tie on some triad loops, so allow one miss across library versions.
    assert tempo == 24 and key >= 23 and intro == 24, (tempo, key, intro)


def test_wildcards_are_expanded_without_a_shell(tmp_path):
    for name in ("b.wav", "a.wav"):
        (tmp_path / name).touch()
    assert [p.name for p in profile_track.expand([tmp_path / "*.wav"])] == ["a.wav", "b.wav"]
    assert profile_track.expand([tmp_path / "none.wav"]) == [tmp_path / "none.wav"]


def test_bad_arc_is_an_input_error():
    for arc in ([[0, 0.5], [0.8, 1], [0.4, 0.2]], [[0, 5]]):
        with pytest.raises(rank_candidates.InputError):
            rank_candidates.rank({"spot_seconds": 6, "energy_arc": arc}, [])
