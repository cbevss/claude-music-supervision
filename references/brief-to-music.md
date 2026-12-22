# From brief to music direction

The mappings here are working heuristics used to start a conversation, not research findings. Audition against picture overrules every table.

## Ask for the job, not the genre

Clients describe genres they know. Translate into five measurable or audible choices:

| Choice | Question | Brief field |
|---|---|---|
| Tempo | How fast should the viewer's internal pace be, and how fast is the edit? | `tempo_bpm` |
| Energy arc | Where does it lift, where does it breathe, where is the payoff? | `energy_arc` |
| Mode and harmony | Bright, wistful, unresolved? | `mode` |
| Density and instruments | What leaves room for voice and effects? | ear, `require_tags` |
| Identity | Vocal or instrumental, era, place, organic or electronic | `require_tags` |

## Starting points by intent

| Intent | BPM | Mode | Arc | Instrumentation to search |
|---|---|---|---|---|
| Calm premium product | 70-95 | major or modal | low, slow rise, soft peak | felt piano, strings, sparse percussion |
| Warm everyday optimism | 95-115 | major | medium, rise to end card | acoustic guitar, claps, light drums |
| Confident launch | 100-128 | minor or major | quiet tension, drop, full | synth bass, hybrid drums, risers |
| Sport and urgency | 125-160 (or half-time feel) | minor | high from early, breaks before payoff | distorted bass, big drums |
| Sincere testimonial | 60-85 | major | flat and low | pad, single instrument |
| Playful explainer | 105-125 | major | steady | pizzicato, mallets, muted bass |

## Tempo that fits the spot

Bars of 4/4 in a spot: `bars = seconds x BPM / 240`. A whole number of bars lets the track start and end on the bar without time-stretching.

| Spot | Whole-bar tempos between 80 and 140 (bars) |
|---|---|
| 6 s | 80 (2), 120 (3) |
| 15 s | 80 (5), 96 (6), 112 (7), 128 (8) |
| 30 s | 80 (10), 88 (11), 96 (12), 104 (13), 112 (14), 120 (15), 128 (16), 136 (17) |

Leave room for the ending: a final hit needs 1 to 2 seconds of ring-out inside the spot, so often one bar fewer is played than the table shows.

Frames per beat: `fps x 60 / BPM`. Whole numbers make cuts on the beat exact: at 25 fps 75 (20), 100 (15), 125 (12), 150 (10); at 24 fps 80 (18), 90 (16), 96 (15), 120 (12), 144 (10). Other tempos work, but cut positions must be rounded from the running time, never by adding a rounded beat length (audio-beat-analysis).

## Writing the energy arc

`energy_arc` is a list of `[position, energy]` with both from 0 to 1. Position is the fraction of the spot; energy is relative to the loudest part of the track (0 means 24 dB or more below it).

| Shape | Value | For |
|---|---|---|
| Build | `[[0,0.35],[0.4,0.55],[0.75,0.9],[1,1]]` | reveal then end card |
| Drop at the reveal | `[[0,0.4],[0.45,0.4],[0.5,1],[1,0.9]]` | product reveal on the drop |
| Bed under voice | `[[0,0.6],[1,0.6]]` | narration led |
| Lift and breathe | `[[0,0.8],[0.5,0.5],[0.8,1],[1,0.7]]` | 30 s with a quiet product beat |

Put the step at the timecode of the cut it serves: a reveal at second 14 of 30 is position 0.47.

## Voice-over and lyrics

- Speech intelligibility lives mostly between about 1 and 4 kHz. Prefer beds that are sparse there, or ask for stems and drop the lead.
- Sung words compete with spoken words. Use an instrumental version under narration and bring vocals back on the end card.
- Read every lyric line and the song's public associations. A cheerful chorus over a verse about loss gets noticed.

## Search terms that work in libraries

Combine one of each: feel (`warm`, `tense`, `triumphant`), function (`underscore`, `build`, `sting`), instrument (`felt piano`, `pluck synth`), tempo range, and `no vocals` or `stems`. Search by reference attributes rather than by naming a famous song: names invite sound-alikes.

## Presenting the shortlist

Show three routes that differ on one axis each (tempo, organic against electronic, vocal against none), each cut to picture at the same level, with price, licence scope and lead time beside it. Matching playback loudness matters: the louder option tends to win.
