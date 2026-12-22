# Advanced: delivery pack for a locked spot

The 30 s spot is locked at 25 fps: the library track runs for 27 s 12 frames, then a CC BY track closes under the end card. This checks the licences with evidence hashes, shows what happens when the media plan widens, and builds the cue sheet and credits.

Status: Tested on Windows 11, Python 3.13.14 (standard library only).

From this folder:

```bash
python ../../scripts/ledger.py ledger.json project.json --require-files --today 2026-12-22
python ../../scripts/ledger.py ledger.json project-widened.json --require-files --today 2026-12-22
python ../../scripts/cue_sheet.py ledger.json project.json --format csv --out cue_sheet.csv
python ../../scripts/cue_sheet.py ledger.json project.json --format md --out cue_sheet.md
python ../../scripts/attribution.py ledger.json project.json --out credits.txt
python ../../scripts/attribution.py ledger.json project.json --format endcard --full-url https://example.org/halden/credits
```

Expected:

1. First check: exit 0; library track CLEAR, CC BY track REVIEW (Content ID status unknown).
2. Widened plan (adds cinema and the US): exit 1; the library track is BLOCKED for `media` and `territory`.
3. `cue_sheet.csv`, `cue_sheet.md` and `credits.txt` match the committed files. Only the CC BY track needs a credit.

The licence files under `licences/` are fictional stand-ins so the hash check has something to verify. They grant nothing.
