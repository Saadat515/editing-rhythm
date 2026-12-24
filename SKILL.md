---
name: editing-rhythm
description: Edit video with professional rhythm: where to cut, how long to hold, when animation enters and exits, and how cuts and motion lock to the music beat, with beat-frame calculators and cut-list checks. Use whenever editing, pacing, cutting to music, or timing animation against an edit.
---

# Editing Rhythm

Scripts and references live next to this file: every `scripts/...`, `references/...` and `examples/...` path below is relative to this skill's folder, not to the project being edited. Run them from the skill folder (or prefix the skill folder's path).

## Find the rhythm before cutting

- Identify the pulse of the piece first. Music tempo, narration cadence, or the subject's own movement decides where cuts belong. Never cut on a grid the material did not give you.

- Establish BPM and the beat offset from the track, not by assumption: metadata/DAW/analysis for BPM, verified by counting beats; the offset is the timeline frame of the first downbeat, measured on the waveform. Confirm meter and any tempo changes. See [rhythm and music](references/rhythm-and-music.md).

- Map the beats before placing a single cut: `python3 scripts/beat_map.py <bpm> <fps> <seconds> [--meter 3/4] [--offset-frames N] [--tempo-change FRAME:BPM]` prints beat frames, downbeats and the shared duration table. Keep the exact fps (29.97 is not 30).

- No music is still a grid: mark breaths, stressed words and sound events, then `python3 scripts/beat_map.py --no-music --fps <fps> --markers <frames>` maps the cut windows.

- Read [rhythm and music](references/rhythm-and-music.md) before syncing cuts or animation to a track, and [editing grammar](references/editing-grammar.md) before choosing cut types.

- Check a cut list with the gate: `python3 scripts/cut_check.py <cuts.json>` — exit 0 pass, exit 1 issues, exit 2 unreadable input. Golden inputs live in `examples/` (`cut_check.example.json` passes, `cut_check.issues.json` fails, `cut_check.no-music.json` passes); run `python3 scripts/cut_check.py --help` for the full schema, including offset, meter, tempo changes, subdivision and declared intent.

## Cut with intention

- Every cut answers a question or asks one. Cut on movement, on a look, on a completed gesture, or on the beat, and be able to say which.

- Eighth-note cuts are on the grid, not off the beat. A cut deliberately off every grid point is expressive editing when declared (`"intent": "expressive"`), and a failure only when undeclared.

- Vary shot length on purpose. Uniform lengths read as a slideshow. Shortening shots build pressure, lengthening shots release it, and a long hold after fast cutting lands like a punchline.

- Protect the hook and the ending. The first two seconds earn the watch, the last shot earns the memory. Spend your best timing there — unless the format declares a slow open on purpose, with the reason stated.

- Leave breathing room. A beat of near-stillness after a reveal lets the eye land. Editors who cut everything tight make nothing feel important. If the piece deliberately has no hold, declare it instead of skipping it silently.

## Time animation to the edit

- Read [animation in and out](references/animation-in-out.md) before timing entrances, exits and transitions against cuts and music. It holds the one shared duration table and the hierarchy with twelve-principles-animation: that skill owns how long a move lasts (slide 9–15f, stagger 2–6f at 30 fps), this skill owns which beat it lands on. The musical unit guides, the duration range limits — never stretch a slide to fill a slow beat.

- **Entrance start = landing beat − duration**, so the settle lands on the beat. Starting a one-beat entrance a few frames before a beat lands it almost a beat late; a few frames early is anticipation only.

- Exits anticipate the cut: exit start = cut frame − exit duration, so the cut itself feels like the completion, not an interruption.

- Match velocity across cuts. Incoming movement continues outgoing movement in direction and speed, or deliberately reverses it for contrast. Accidental mismatch reads as a mistake.

- Stagger related elements by the table offset (2–6f at 30 fps) in reading order. Elements landing a full eighth apart are sequential entrances on subdivisions, not a stagger; time each landing.

## Pace by format

- Read [pacing by format](references/pacing-by-format.md) for reels, real-estate, map animation, spec spots and talking-head work before setting shot lengths. Its hook/hold numbers are per-format defaults; declared intent with a reason overrides them.

- State timing in frames and seconds at the delivery frame rate. Give beat numbers for musical cuts, not vague advice to cut on the beat.

## Review like an editor

- Watch muted first. If the rhythm reads without sound, the cutting is structural. Then watch with sound and check the beat lock.

- Name the three rhythm failures when they appear: metronome cutting with uniform lengths, beat-blind cutting that ignores the track, and breathless cutting with no holds — each excused only by declared intent, never by silence.

- Give a direct verdict with frame-level fixes: move this cut two frames earlier to the downbeat, hold this shot one bar longer, start this exit four frames before the cut. Run cut_check on the revised list and report its exit code.
