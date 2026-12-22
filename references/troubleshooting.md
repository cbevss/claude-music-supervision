# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `unknown-licence` | free text such as "royalty free" | use an id listed by `licences.py` |
| `grant-unstated` | the entry omits a right | copy it from the licence; if the licence is silent, ask the licensor |
| `grant-type` | a right entered as text (`"no"`) or a list entered as a string | use `true`/`false`, lists and whole numbers |
| `nc` although `commercial` is false | the project has `paid_advertising` true or `online-paid` in `media` | paid media is treated as commercial; correct the project or replace the track |
| `evidence-missing` | path is not relative to the ledger | store under `licences/` beside it |
| `evidence-changed` | file edited or re-saved; line endings changed by version control | keep the original bytes; mark PDFs binary |
| `file-changed` in ranking | audio differs from the licensed download | re-download the licensed file or re-record the hash after checking |
| All tracks excluded, "no ledger entry names this file" | `file` missing or differs from the audio name | make them match exactly |
| Claim on a licensed track | licensor registered it with Content ID | send certificate to licensor; dispute only with rights in hand |
| Claim on a CC0 track | someone else registered it, or the uploader did not own it | if ownership cannot be shown, replace |
| `error: ... silent` or `shorter than 3 s` | wrong file | export again |
| M4A or AAC fails to load | decoder not available | `ffmpeg -i in.m4a out.wav` |
| First profile run is slow | librosa compiles some routines on first use | normal; later runs are faster |
| Tempo double or half | octave ambiguity | `--start-bpm 80` (or the felt tempo) |
| `does not exist in drop-frame` | a skipped frame number such as `00:01:00;00` | read the timecode from the editor, or use `:` for non-drop |
| `music spans ... but spot_seconds is` | cues run past the spot, or the length is out of date | correct the cue out or `spot_seconds` |
| `shares do not add up` | missing co-writer or publisher | get the split sheet; do not guess |
