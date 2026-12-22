# Basic: profile one track

Makes a synthetic track with known properties (96 BPM, A minor, two-bar intro, 16 bars) and measures it.

Status: Tested on Windows 11, Python 3.13.14, librosa 1.1.0, numpy 2.5.5.

From this folder:

```bash
python ../../scripts/make_test_tracks.py --out out --bpm 96 --key A --mode minor --intro-bars 2 --bars 16 --name first
python ../../scripts/profile_track.py out/first.wav
```

Expected (abridged from the run here):

| Field | Truth | Measured |
|---|---|---|
| `duration_s` | 40.0 | 40.0 |
| `tempo_bpm` | 96 | 96.0 |
| `key` | A minor | A minor, confidence `low` (runner-up A major, margin 0.027) |
| `intro_s` | 5.0 | 4.71 |

The low key confidence is the point of the field: the parallel major scores almost as well, so decide mood by ear.
