---
name: music-supervision
description: "Choose and clear music for adverts: brief to tempo and mood, ranking, CC0, CC BY, royalty-free and sync licences, licence ledger, cue sheet, credits. Use for picking a track, asking can we use this song, replacing a temp track, trending sounds on brand posts, Content ID claims. Not for cutting music to length (commercial-music-editing), beat timestamps (audio-beat-analysis), sound effects (cinematic-sound-design) or loudness (audio-mastering)."
license: MIT
compatibility: "Python 3.10+. Licence, cue sheet and credit scripts use the standard library only. Track profiling needs numpy and librosa (tested with 1.1.0); PNG reports need matplotlib."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: audio
---

# Music supervision

Turn a creative brief into a music direction, shortlist tracks by measurement and by ear, and keep proof that each one may be used where the film will run. Core principle: **a track that is not cleared is not a candidate**. Check the licence before anyone falls in love with it, and treat any right the paperwork does not state as not granted.

This is production guidance, not legal advice. For anything with a material budget, a famous song, a sound-alike, or terms you cannot read plainly, tell the user to have a lawyer or a clearance specialist confirm.

## Settle first

Look in the project for a script, storyboard, rough cut, marker file, existing audio folder and any licence files. Then ask only what is missing:

1. **Where will it run?** Media (organic online, paid online, TV, radio, cinema, in-store, events), territories, first and last date, audience size for broadcast.
2. **Who is it for?** Commercial or not. Client, product, agency. Will cut-downs or other language versions follow?
3. **Money and time.** Music budget for all rights, and the date a licence must be signed. A commercial release cannot be cleared in a day.
4. **What must the music do?** Lead, support a voice-over, or mark the end card. Vocals allowed? Anything the brand must avoid?

Record the answers in a project file (`templates/project.json`). Every licence check is made against it.

## Choose the source

| Need | Use | Avoid |
|---|---|---|
| Paid advert, small budget, fast | Production library or royalty-free licence whose tier names your media and audience | Assuming "royalty-free" means any use: it describes how you pay, not what you may do |
| Zero budget | CC0 or CC BY 4.0, with the page captured | NC, ND and (without written client consent) SA tracks |
| A known released song | Sync licence from every publisher **and** master licence from the recording owner | Treating one of the two as enough; re-recording without the publisher |
| A sound you own | Commission with written assignment or exclusive licence, stems delivered | A handshake with a freelancer |
| Social post or ad using in-app sounds | Only the platform's library for businesses, on that platform; capture its terms | Trending or general-library sounds on a brand post, or carrying the audio to another platform |
| Old "public domain" music | Confirm the composition **and** this recording, per territory | A modern recording of an old tune |
| Generated music | Service terms that expressly allow advertising, saved with the file | Promising exclusivity or ownership |

## Workflow

1. **Direction.** Write the brief as `templates/brief.json`: spot length, tempo and tolerance, mode, energy arc, maximum intro. Read `references/brief-to-music.md`. Exit: the user agrees one sentence on what the music must make the viewer feel.
2. **Longlist** 10 to 30 tracks from sources whose terms fit the project file. Capture each licence page or certificate on the day you download. Exit: every file has a ledger entry with evidence.
3. **Licence gate** before listening seriously: `ledger.py ledger.json project.json --all`. Exit: BLOCKED tracks removed or a named action to unblock them.
4. **Profile** the survivors with `profile_track.py`, then **rank** with `rank_candidates.py`. Exit: 3 to 5 tracks, each with an in-point.
5. **Audition against picture**, not alone. Check: tempo by tapping, the in-point lands on a downbeat, lyrics do not fight the voice-over, the end has a usable button. Exit: one choice and one cleared backup.
6. **Edit** (commercial-music-editing if installed; otherwise cut on bar lines with short equal-power crossfades). Confirm the licence allows that edit.
7. **Lock the paperwork.** Final cue in/out into the project file, then `ledger.py --require-files`, `cue_sheet.py`, `attribution.py`. Exit: no BLOCKED rows, every REVIEW row answered in writing, cue sheet and credits delivered.
8. **After publishing.** Clear Content ID claims with the saved evidence; diary each licence end date and take the film down or renew before it.

Read `references/workflows.md` for the full procedure, the quote request and the decision points.

## Rules and reasons

- **Two copyrights.** The composition and the recording are separate works with possibly different owners. A cover or re-record removes the master fee, never the publishing one.
- **Syncing is adapting under CC.** CC 4.0 says music synched to moving images always produces Adapted Material. So ND tracks cannot go under picture at all, and an SA track would require the finished film to carry the same licence.
- **NC is out for advertising.** NonCommercial means not primarily intended for or directed towards commercial advantage; an advert is exactly that.
- **CC BY needs all of:** creator, copyright and licence notices if supplied, licence name and link, link to the source, and a statement that you changed it. CC 4.0 lets a link to a credits page carry this where the medium is too small. Versions before 4.0 also want the title and have no 30-day cure.
- **Paying is not owning.** A commissioned track needs a contract that assigns or licenses both layers; the ledger blocks COMMISSION entries without that basis.
- **CC0 is not a warranty.** It waives the uploader's rights; if the uploader did not own the track, you have nothing. Check the source.
- **There is no safe number of seconds.** No rule permits using a short snippet without permission.
- **Save evidence, not links.** Pages change and libraries close. A dated copy with a hash is what you can show later.
- **File the cue sheet even for library music.** It is how composers are paid for broadcast; societies ask for all music.
- **Temp tracks set expectations.** Never cut to a song that cannot be licensed without telling the client the price and the fallback.
- **Estimates are not facts.** Tempo can be read at half or double time and key can be read as its relative or parallel. Confirm by ear.

## Failure, cause, fix

| Failure | Cause | Fix |
|---|---|---|
| Ad rejected or muted on a platform | Content ID match, licence never registered to the channel | Send certificate to licensor or use the platform dispute process; whitelist before upload |
| Library track used in TV, only web covered | Tiered licence bought at the lowest tier | Buy the broadcast tier for the intended audience; re-run the ledger check |
| "It was free on a video site" | Re-upload without rights | Find the rights holder or replace |
| Licence expired while ads still run | Term shorter than flight | Set `flight_end`; the check blocks shorter terms |
| Client wants it to sound like a famous song | Sound-alike brief | Decline to imitate a specific song or singer; brief tempo, instrumentation and feel instead |
| Credit missing on paid social | No place planned for it | Declare `attribution_placements` at the start, or choose a no-credit licence |

More in `references/troubleshooting.md`.

## Acceptance criteria

- `ledger.py ... --require-files` exits 0; each REVIEW warning has a written answer.
- Every cued track has: title, creator, source URL, licence id, dated evidence, and (contract licences) media, territory, term, paid-advertising and edit rights.
- Cue sheet: durations match the locked picture to the second, shares total 100 per side, no `check:` lines.
- Credits present wherever declared, with licence links.
- Chosen tempo within the brief tolerance (or a stated reason), intro inside the limit, key and mood confirmed by ear.
- A cleared backup track exists.

Full checklists: `references/quality-control.md`.

## Scripts

```bash
python "${CLAUDE_SKILL_DIR}/scripts/ledger.py" ledger.json project.json --require-files
python "${CLAUDE_SKILL_DIR}/scripts/profile_track.py" music/*.wav --out profiles.json
python "${CLAUDE_SKILL_DIR}/scripts/rank_candidates.py" brief.json profiles.json --ledger ledger.json --project project.json --out ranking.json
python "${CLAUDE_SKILL_DIR}/scripts/cue_sheet.py" ledger.json project.json --format csv --out cue_sheet.csv
python "${CLAUDE_SKILL_DIR}/scripts/attribution.py" ledger.json project.json --format description
python "${CLAUDE_SKILL_DIR}/scripts/render_report.py" ranking brief.json profiles.json ranking.json --out ranking.png
python "${CLAUDE_SKILL_DIR}/scripts/licences.py" CC-BY-4.0
python "${CLAUDE_SKILL_DIR}/scripts/make_test_tracks.py" --out test_tracks
```

`profile_track.py` expands `*` itself, so the command also works in PowerShell and cmd. Ledger file paths for evidence are relative to the ledger. `ledger.py` checks the record, not its truth: read the licence yourself and copy what it says.

## Read when

| File | Open it when |
|---|---|
| `references/brief-to-music.md` | translating a brief into tempo, mood, energy, genre and search terms |
| `references/licences.md` | deciding what CC, royalty-free, library, sync, public-domain or generated music permits; writing credits |
| `references/fundamentals.md` | you need rights, parties, identifiers, cue-sheet fields or how the scores are computed |
| `references/workflows.md` | running a full job, requesting a quote, handling cut-downs and renewals |
| `references/advanced-techniques.md` | negotiating, sound-alike risk, stems, versioning, ambiguous tempo or key |
| `references/quality-control.md` | before delivery |
| `references/troubleshooting.md` | a claim, a blocked check or a wrong measurement |
| `references/compatibility.md` | installing on another platform or judging what was tested |
| `references/sources.md` | checking where a claim comes from |
| `templates/` | starting a brief, project, ledger or quote request (`templates/ledger.schema.json` defines the ledger) |
| `examples/basic/README.md`, `examples/intermediate/README.md`, `examples/advanced/README.md` | you want a worked run: profiling, ranking with the licence gate, delivery pack |

## Related skills

- **commercial-music-editing**: cutting to 6, 15, 30 or 60 seconds, button endings, ducking. Without it: cut on bar lines, crossfade 10 to 30 ms, end on a downbeat.
- **audio-beat-analysis**: beat and downbeat timelines for animation. This skill's tempo is for choosing, not for frame sync.
- **cinematic-sound-design**: effects and ambience. **audio-mastering**: loudness, true peak, voice balance.
- **creative-video-director**: the concept the music serves.

If a neighbour is not installed, say where this skill stops and carry on with the basics.
