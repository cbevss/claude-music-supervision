# Workflows

## Contents

- Full job
- Clearing a released song
- Cut-downs, versions and renewals
- Auditing an existing film

## Full job

1. **Intake.** Fill `templates/project.json`. `media` values: online-organic, online-paid, broadcast-tv, broadcast-radio, cinema, in-store, events, apps-games, internal. Territories are two-letter country codes; in a grant, `WW` means worldwide. Ask for the widest plausible use now: widening later is a new negotiation from a weak position.
2. **Direction.** `templates/brief.json` (`references/brief-to-music.md`). Agree it before searching.
3. **Search.** Two or three sources whose standard terms already fit. For each download save: the audio, the licence text or certificate, a capture of the track page showing title, creator and licence, and the invoice. Put them in `licences/` beside the ledger.
4. **Ledger.** One entry per track (`templates/ledger.json`, schema beside it). `file` must equal the audio file name so ranking can join on it. Add `sha256` of the evidence, and of the audio if you want swaps detected.

   ```bash
   python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" licences/certificate.pdf
   ```

5. **Gate, profile, rank.**

   | Result | Action |
   |---|---|
   | BLOCKED nc, nd, sa | replace, or obtain a separate written licence and record it as SYNC-DIRECT or a library licence |
   | BLOCKED media, territory, term, audience, paid-ads | buy the wider tier or get an amendment; then update `grant` |
   | BLOCKED commission-rights, half-cleared, pd-layer | get the missing layer in writing, then record its status, licensor or basis under `rights` |
   | BLOCKED grant-unstated | read the licence again; if silent, ask the licensor in writing |
   | REVIEW content-id | ask the licensor to clear the channel; set `content_id` to `no` only with that in writing |
   | REVIEW evidence, old-version | save the page; check the version's conditions |

6. **Audition** the top five against the cut, level matched. Listen for: downbeat at the in-point, payoff on the right picture, lyric content, a clean ending, how it survives a phone speaker.
7. **Edit and lock.** Enter each cue's `in`, `out` (timeline timecode), `usage`. Music under an end card is a cue like any other.
8. **Deliver:** edited master, cue sheet (CSV plus the society's form if required), credits text, ledger with evidence folder, and a note listing each licence end date and renewal contact.

## Clearing a released song

1. Identify writers, publishers and master owner (society repertoire search, release credits, ISRC and ISWC).
2. Send `templates/quote-request.md` to all of them on the same day with identical terms.
3. Expect questions about product and context; some writers refuse categories outright.
4. Treat a quote as expiring; confirm the validity date. Get every party's written approval before the edit is presented as final.
5. Sign, save the agreements, set both rights layers to `licensed`, record `grant`.
6. If any party declines or misses the date, switch to the backup. Never ship on a pending approval.

## Cut-downs, versions and renewals

- List every deliverable in the quote: 30, 15, 6 s, other aspect ratios, languages. A licence for "one spot" may not cover them.
- Looping, re-ordering sections, muting vocals from stems and changing lyrics are edits; confirm each is allowed. Set `modifications` on CC BY entries to describe what you did.
- At flight extension, change `flight_end` and re-run the check before the media is booked.
- A perpetual licence for a finished film usually does not extend to a new edit next year. Check whether the grant names the project.

## Auditing an existing film

When handed a finished video with unknown music:

1. List cues with timecodes. Ask for the edit project and download history.
2. For each cue find the source file and its terms. Unknown provenance stays unknown: enter it with a blank licence id, which the check blocks.
3. Do not "clear" a track by finding a similar listing: match the audio itself.
4. Report blocked cues with the cheapest fix for each: replacement, wider tier, direct licence, or takedown.
