# Fundamentals

## Contents

- Rights and parties
- Licence dimensions
- Identifiers
- Cue sheets
- Measurements and scores

## Rights and parties

A recording of a song carries two copyrights. The musical work (composition and lyrics) belongs to writers, usually administered by publishers. The sound recording belongs to whoever made or bought the master. US Copyright Office Circular 56A: they are "two separate works", and registering one does not cover the other.

| Party | Gives | Paid through |
|---|---|---|
| Publisher, writer | sync licence | negotiated fee; performance royalties via a society (PRS, ASCAP, BMI, SOCAN, APRA and others) |
| Label, master owner | master use licence | negotiated fee |
| Library | both, in one licence | licence fee or subscription; composers may still collect broadcast performance royalties |
| Performers | usually via the master owner | union or session terms can add re-use fees for adverts; ask |

## Licence dimensions

A licence is the product of every one of these. Missing any one is missing the right: media, territory, term (start and end), paid advertising, commercial use, audience cap, named project or unlimited, edits and lyric changes, exclusivity, licensee (agency or client), sub-licensing, renewal price.

## Identifiers

| Code | Identifies | Form |
|---|---|---|
| ISRC | a recording | 12 characters: 5-character prefix (first two letters), 2-digit year of assignment, 5-digit designation; hyphens are display only |
| ISWC | a composition | `T-034.524.680-1`: T, nine digits, check digit `(10 - (1 + sum(i x d_i)) mod 10) mod 10` |
| IPI name number | a writer or publisher | digits, issued through societies |

The ISRC year is the year the code was assigned, not necessarily of recording. A prefix does not tell you the current owner.

## Cue sheets

A cue sheet lists every piece of music in a film or spot so that societies can pay the writers. Include library and royalty-free music: APRA AMCOS states that all music must be supplied, and asks you to say so if the sheet is incomplete.

| Field | Note |
|---|---|
| Production, spot title, product, ad identifier, production company, duration, first air date | identifies the advert |
| Cue number, title, in, out, duration | from the locked picture |
| Usage | background or visual (performed on camera), instrumental or vocal, theme, logo |
| Composers and publishers | name, society, IPI, share |
| Performer, ISRC, ISWC, source library | matching aids |

Abbreviations used on many sheets: BI background instrumental, BV background vocal, VI visual instrumental, VV visual vocal, MT main title, ET end title, LOGO. Societies use their own lists (APRA AMCOS: Background, Featured/Visual, Opening Theme, Closing Theme, Logo); `cue_sheet.py --usage-labels apra` maps to those. Use the form the receiving society or broadcaster gives you. Rules for how commercials are reported differ between societies; ask the agency's traffic department or the society.

Shares: `cue_sheet.py` accepts writers totalling 100 and publishers totalling 100, or both sides together totalling 100. Durations are whole seconds, half rounded up.

Timecode: at 29.97 drop-frame, frame numbers 00 and 01 are skipped at each minute except every tenth (four numbers at 59.94); no frames are discarded. Writing `;` before the frames selects it.

## Measurements and scores

All are estimates from `profile_track.py` (22050 Hz mono, hop 512).

**Tempo.** librosa's beat tracker, then a least-squares line through the beat times; `BPM = 60 / slope`. The refinement matters: librosa's tempo estimate is one autocorrelation lag, so near 120 BPM the neighbouring possible values are 117.45 and 123.05. `beat_interval_spread` (standard deviation over mean of the intervals) above about 0.1 suggests rubato, a tempo change or a wrong grid.

**Key.** Mean constant-Q chroma of the harmonic part, correlated with the 24 rotations of the Krumhansl-Schmuckler profiles. `confidence` is high when r >= 0.7 and the margin over the runner-up >= 0.1, low when the margin < 0.05. Typical confusions: relative (C major, A minor), parallel (A major, A minor), fifth. Modal and atonal music has no meaningful answer.

**Energy.** RMS level in a 1 s window every 0.5 s, mapped so the 95th percentile is 1 and 24 dB below it is 0. It is level, not perceived intensity: a sparse loud kick and a dense quiet wall read differently from how they feel. `onsets_per_s` helps judge density.

**Intro.** Beat by beat, the mean level of the next four beats minus the previous four; the largest rise of at least 3 dB in the first 45% of the file marks the end of the lead-in. A track that opens at full arrangement reads 0.

**Ranking score** (0-100), weighted mean of the parts present:

| Part | Weight | Value |
|---|---|---|
| tempo | 0.30 | 1 within tolerance, falling to 0 at three tolerances; half or double time scores at most 0.85 |
| arc | 0.40 | `1 - RMSE / 0.5` between the brief's arc and the best window of spot length (24 sample points) |
| mode | 0.15 | 1 match, 0 mismatch, 0.5 when key confidence is low |
| intro | 0.15 | 1 if the intro remaining after the in-point is within the limit, then linear fall |

In-points are beat times, not necessarily downbeats. The score orders a listening session; it cannot hear whether a track is good.
