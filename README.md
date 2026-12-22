<p align="center">
  <img src="assets/banner.svg" alt="Music Supervision: Choose the right track and prove you are allowed to use it" width="100%">
</p>

# Music Supervision

> With this skill installed, Claude can turn a creative brief into a music direction, rank candidate tracks, check their licences against the planned use, and produce the cue sheet and credits.

[![Validate](https://github.com/cbevss/claude-music-supervision/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-music-supervision/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-music-supervision?sort=semver)](https://github.com/cbevss/claude-music-supervision/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

Picking music for an advert fails in two ways: the track does not serve the picture, or nobody can show it was allowed there. This skill handles both, in that order of risk: the licence gate runs before the ranking, and any right the paperwork does not state is treated as not granted.

It is production guidance and record keeping, not legal advice.

![Energy curves of four synthetic candidate tracks with the chosen 30 second windows and two tracks excluded by licence](assets/previews/ranking.png)

Output of `scripts/render_report.py ranking` (matplotlib 3.11.2) on four synthetic tracks made by `scripts/make_test_tracks.py` and measured by `scripts/profile_track.py` (librosa 1.1.0). The artists and licences are fictional.

## What it does

- Turns a brief into tempo, mode, energy arc and search terms, including tempos that give whole bars in 6, 15 and 30 s spots.
- Measures tempo, key estimate, energy curve and intro length, and finds the section of each track that best follows the brief's arc.
- Checks a licence ledger against a project's media, territories, dates, audience, paid use and edits: blocks NC and ND under picture, ShareAlike without consent, unstated grants, short terms and half-cleared sync or commissions.
- Builds cue sheets (CSV, Markdown, JSON; drop-frame aware) and attribution text for CC and library terms.
- Gives the procedure for sync and master quote requests, cut-downs, renewals and Content ID claims.

## Use cases

- Choosing a track for a product spot on a fixed budget.
- Answering "can we use this song in our advert?" from the licence in hand.
- Replacing a temp track that cannot be cleared.
- Auditing the music in a finished film before media is booked.
- Handing a client a cue sheet, credits and licence end dates.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-music-supervision --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-music-supervision --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-music-supervision.git ~/.claude/skills/music-supervision
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-music-supervision.git "$HOME\.claude\skills\music-supervision"`. For a single project, clone into `.claude/skills/music-supervision` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/music-supervision`.

To update: `npx skills update music-supervision --global`. To remove: `npx skills remove music-supervision --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a request is about choosing or clearing music, or you can call it with `/music-supervision`.

```text
Find a music direction for our 30 second kettle advert: calm start, confident end card.
Rank the tracks in music/ against brief.json and tell me where to start each one.
Can we use this CC BY-SA track in a paid social campaign?
Our library licence is the standard tier. Is it enough for regional TV?
Make the cue sheet and credits for this locked cut.
Draft the sync and master quote request for a released song, GB and IE, six months.
The client's temp track is a famous song. What are our options?
We got a Content ID claim on a track we licensed. What do we do?
```

## Example output

`examples/intermediate` ranks four fictional candidates for a paid online and TV spot in GB and IE (`scripts/rank_candidates.py`, output as produced here):

| rank | track | score | tempo | arc | mode | intro | in-point (s) | BPM | licence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | lantern_drive.wav | 94.5 | 1.00 | 0.87 | 1.00 | 0.99 | 1.42 | 100.0 | CLEAR |
| 2 | paper_harbour.wav | 41.9 | 0.33 | 0.61 | 0.50 | 0.00 | 1.74 | 84.0 | REVIEW |

Excluded: `copper_sprint.wav` (NonCommercial licence) and `glass_orchard.wav` (broadcast TV not covered).

The licence gate for the Creative Commons family, drawn from the rules in `scripts/licences.py` by `scripts/render_report.py matrix`:

![Table of Creative Commons licences showing which are clear or blocked for a paid advert, a non-commercial video and unedited commercial audio](assets/previews/licence_matrix.png)

`examples/advanced` produces a [cue sheet](examples/advanced/cue_sheet.md) and [credits](examples/advanced/credits.txt).

## Compatibility

| Item | Status |
|---|---|
| Windows 11, Python 3.13.14 | Tested |
| librosa 1.1.0, numpy 2.5.5, matplotlib 3.11.2 | Tested |
| Linux, macOS, Python 3.10 to 3.12 | Documented, not tested |
| WAV, MP3, FLAC, OGG input (synthetic tracks) | Tested |
| Profiler accuracy on commercial recordings | Conceptual, not measured |
| Cue sheet acceptance by a society or broadcaster | Conceptual |
| Licence rules (no legal review) | Documented, not tested |

Details in [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: Claude Code.

To run the scripts: Python 3.10 or newer. `ledger.py`, `licences.py`, `cue_sheet.py`, `attribution.py` and `rank_candidates.py` use only the standard library. `profile_track.py` needs numpy and librosa; `make_test_tracks.py` needs numpy; `render_report.py` needs matplotlib.

```bash
python -m pip install numpy librosa matplotlib
```

## Repository structure

```text
SKILL.md          working manual Claude reads
references/       brief to music, licences, fundamentals, workflows, advanced, QC, troubleshooting, compatibility, sources
scripts/          profiler, ranker, ledger check, cue sheet, credits, reports, test tracks, validator
templates/        brief, project, ledger with JSON Schema, quote request
examples/         basic (profile), intermediate (rank), advanced (delivery pack)
tests/            pytest suite
assets/           banner and previews
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests cover the licence rules case by case, timecode and identifier maths with known answers, cue sheet and credit round trips against the committed example files, ledger schema validation, the profiler against synthetic tracks of known tempo, key and intro length, and `--help` for every script. CI runs the same two commands on ubuntu-latest.

Local result on Windows 11, Python 3.13.14: validator 0 errors and 0 warnings; 95 tests passed, 0 failed, 0 skipped. One test profiles 24 synthetic tracks from 70 to 174 BPM; here all 24 gave tempo within 0.5 BPM, the right key and intro length within one beat. That says nothing about accuracy on real recordings, which was not measured. The CI workflow itself has not been run from here.

## Troubleshooting

- **Everything is excluded from the ranking**: each ledger entry's `file` must equal the audio file name.
- **`grant-unstated`**: add media, territories, end, commercial use, paid advertising and edits from the licence text.
- **Tempo double or half**: re-run with `--start-bpm` near the tempo you tap.
- **`grant-type`**: a right was entered as text such as `"no"`; use `true` or `false`.

More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Is a CLEAR result legal clearance?** No. It means the record you entered is consistent with the planned use.

**Can it find or download music?** No. It works on files and licences you supply.

**Why is CC BY-ND blocked for a non-commercial video?** Because CC treats music synched to moving images as adapted material, which ND does not allow you to share.

**Does royalty-free music need a cue sheet?** For broadcast it normally should be listed; APRA AMCOS asks for all music.

## Known limitations

- Rules reflect the licence texts and library terms read on the date in the sources file, and no lawyer reviewed them. Library terms change.
- The ledger records media types, not individual platforms, so a licence tied to one platform needs a manual check. Only TikTok's business music rule was verified.
- Society-specific cue sheet forms and submission systems are not generated.
- Key, tempo and intro are estimates; in-points fall on beats, not necessarily downbeats.
- Energy is signal level, not perceived intensity, and vocals are not detected (tag them in the ledger).
- ASCAP and BMI pages could not be opened during research, so nothing here rests on their rules.

## Related skills

- [commercial-music-editing](https://github.com/cbevss/claude-commercial-music-editing): cutting the chosen track to length, endings and ducking.
- [audio-beat-analysis](https://github.com/cbevss/claude-audio-beat-analysis): beat and onset timelines for animation.
- [cinematic-sound-design](https://github.com/cbevss/claude-cinematic-sound-design): effects and ambience.
- [audio-mastering](https://github.com/cbevss/claude-audio-mastering): loudness, true peak and delivery.
- [creative-video-director](https://github.com/cbevss/claude-creative-video-director): the concept the music serves.

The whole collection: [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections backed by a licence text or a society's own documentation are especially useful; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). No third-party audio is bundled; the test tracks are synthesised by this repository's code.
