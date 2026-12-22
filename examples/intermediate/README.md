# Intermediate: rank four candidates behind the licence gate

A fictional 30 s spot for the Halden kettle, to run as paid online and TV in GB and IE. Four synthetic tracks carry four different fictional licences: a library licence, CC BY 4.0, CC BY-NC 4.0 and a web-only royalty-free licence.

Status: Tested on Windows 11, Python 3.13.14, librosa 1.1.0, matplotlib 3.11.2.

From this folder:

```bash
python ../../scripts/make_test_tracks.py --out out/tracks
python ../../scripts/profile_track.py out/tracks/copper_sprint.wav out/tracks/glass_orchard.wav out/tracks/lantern_drive.wav out/tracks/paper_harbour.wav --out out/profiles.json
python ../../scripts/rank_candidates.py brief.json out/profiles.json --ledger ledger.json --project project.json --today 2026-12-22 --out out/ranking.json
python ../../scripts/render_report.py ranking brief.json out/profiles.json out/ranking.json --out out/ranking.png
```

Expected: `expected_ranking.txt`. The library track ranks first (94.5) with an in-point at 1.42 s that leaves about 3 s of lead-in (the brief's limit) and lets its build follow the arc. The CC BY track ranks second and poorly: too slow, weak key estimate, long intro. The NC track is excluded for its licence and the web-only track because TV is not covered. `profiles.json` is the stored measurement, so the ranking step also runs without audio libraries.

The evidence paths in this ledger are illustrative: the ranking does not open them. The advanced example includes evidence files.
