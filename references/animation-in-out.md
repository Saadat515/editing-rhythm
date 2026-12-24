# Animation in and out, timed to the edit

## Who owns what: duration vs placement
Two skills share this ground, with a fixed hierarchy so they cannot contradict each other:

1. **Readability and format first.** Text reading time, hook, and the format's pacing (see [pacing by format](pacing-by-format.md)) are floors nothing overrides.
2. **twelve-principles-animation owns how long a move lasts** — the duration ranges in the table below (its `references/easing-and-timing.md` is the source; keep the two copies in sync).
3. **editing-rhythm owns where the move lands** — which beat, subdivision or marker the settle hits, and therefore when it starts.
4. **The musical unit is a guide, not a duration.** Half a beat / one beat / one bar suggests a size; when the unit falls outside the duration range, the range wins. A slow tempo never stretches a slide to fill a whole beat, and a fast tempo never crushes it below the range minimum — span more beats instead.

## Shared duration table (at 30 fps; scale by fps/30, round, minimum 1 frame)
| Move | Duration | Musical-unit guide |
|---|---|---|
| Pop / micro feedback | 4–8f | half a beat |
| Slide / UI entrance | 9–15f, plus 4–8f settle | one beat |
| Title / hero reveal | 18–30f with anticipation | one bar |
| Stagger offset between related elements | 2–6f | eighth note, only if the eighth falls in range |
| Hold after a reveal | at least 12f of near-stillness | half a bar, whichever is longer |
| Camera move (map, product) | 45–90f, ease-in-out | phrases, not beats |

Worked check at 90 BPM, 30 fps: one beat is 20f and an eighth is 10f, but a slide is still 9–15f and a stagger still 2–6f. The old "slide = one beat = 20f, stagger = eighth = 10f" reading is wrong; `scripts/beat_map.py` prints the clamped values. If elements arrive a full eighth apart at a slow tempo, that is sequential entrances landing on subdivisions, not a stagger — name it that way and time each landing.

## Entrances
- **Start = landing beat − duration.** Pick the duration from the table, pick the beat (or subdivision, or no-music marker) the settle must land on, and subtract. The landing is what the eye timestamps.
- Never start a long entrance "two to four frames before the beat" and expect it to settle on that beat: a one-beat slide started 3f before a beat settles almost a full beat late. Two to four frames early is only the anticipation counter-move, which sits before the entrance proper.
- Anticipation belongs before the start: the counter-move happens in the silence before the hit, then the entrance runs its full table duration into the landing beat.
- Stagger by the table offset (2–6f at 30 fps) in reading order; use eighth-note landings only when each element is meant to be read as its own musical event.

## Exits
- Exits are faster than entrances. Leaving is less important than arriving.
- Start the exit before the cut so the cut completes the motion: exit start = cut frame − exit duration. An element still fully present at the cut feels amputated.
- Exit direction continues the entrance logic or reverses it for a deliberate snap back.

## Transitions
- A transition is a shot, not a gap. It needs anticipation, a peak and a settle, timed to a beat or a fill.
- Match velocity across the transition. Incoming speed equals outgoing speed at the join.
- Sound sells the transition: whoosh on the move, click on the lock, thud on the landing.

## Text and titles
- Title settles on a downbeat, out before the next phrase. Reading time is a floor, not a target: if the title needs longer than the bar, the bar loses.
- Word-by-word captions follow speech stress, not a fixed interval.
- A title that settles exactly on a musical accent feels designed. The same title four frames late feels broken.

## Holds
- After any reveal, hold at least 12f at 30 fps (scaled) and at least half a bar before the next event, whichever is longer — unless the piece declares no hold on purpose (continuous camera move, breathless montage); declare it, with the reason, instead of silently skipping it.
- Holds breathe with secondary motion: slow push-in, drifting light, ambient sound.
