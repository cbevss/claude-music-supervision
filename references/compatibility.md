# Compatibility

Statuses: **Tested** (run here), **Documented, not tested**, **Conceptual**.

| Item | Status | Detail |
|---|---|---|
| All scripts and tests on Windows 11 | Tested | Python 3.13.14 |
| numpy 2.5.5, scipy 1.18.1, librosa 1.1.0, soundfile 0.14.0 | Tested | profiler; scipy comes in as a librosa dependency |
| matplotlib 3.11.2 | Tested | PNG reports |
| jsonschema 4.26.0 | Tested | tests only |
| Linux (CI runs the tests on ubuntu-latest) | Documented, not tested | not run here |
| macOS | Documented, not tested | standard library, numpy and librosa only |
| Python 3.10 to 3.12 | Documented, not tested | syntax used needs 3.8 or later for the standard-library scripts |
| librosa before 1.0 | Documented, not tested | the functions used exist in 0.10; `librosa.beat.beat_track` may return tempo as an array, which the code handles |
| WAV input | Tested | 16-bit mono synthetic files |
| FLAC, OGG, MP3 input | Tested | one synthetic track encoded with FFmpeg 9.1; tempo and key as for the WAV, intro within 0.06 s |
| Profiler accuracy on synthetic tracks | Tested | 24 tracks, 70 to 174 BPM: tempo within 0.5 BPM, key and intro within one beat all 24/24 (`test_profiler_sweep`) |
| Profiler accuracy on commercial recordings | Conceptual | not measured; expect octave and key errors |
| Acceptance of the cue sheet by any society or broadcaster | Conceptual | generic layout; use their form where one is supplied |
| Licence rules | Documented, not tested | follow licence texts and library terms read on the dates in the sources file; no legal review |
| Content ID and platform behaviour | Documented, not tested | from help pages; nothing was uploaded |

The accuracy figure comes from tracks made by `make_test_tracks.py`: steady click-like drums and triads. Real music is harder; the figure shows the code works, not how well it will do on your library.
