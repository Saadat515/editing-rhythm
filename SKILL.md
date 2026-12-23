---
name: editing-rhythm
description: Edit video with professional rhythm: where to cut, how long to hold, when animation enters and exits, and how cuts and motion lock to the music beat, with beat-frame calculators and cut-list checks. Use whenever editing, pacing, cutting to music, or timing animation against an edit.
---

# Editing Rhythm

## Find the rhythm before cutting

- Identify the pulse of the piece first. Music tempo, narration cadence, or the subject's own movement decides where cuts belong. Never cut on a grid the material did not give you.

- Map the beats before placing a single cut. Use `python3 scripts/beat_map.py <bpm> <fps> <seconds>` to get beat frames, bar frames and safe cut points.

- Read [rhythm and music](references/rhythm-and-music.md) before syncing cuts or animation to a track, and [editing grammar](references/editing-grammar.md) before choosing cut types.

- Check an existing cut list against the beat. Use `python3 scripts/cut_check.py <cuts.json>` and report off-beat cuts, uniform shot lengths and missing breathing holds.

## Cut with intention

- Every cut answers a question or asks one. Cut on movement, on a look, on a completed gesture, or on the beat, and be able to say which.

- Vary shot length on purpose. Uniform lengths read as a slideshow. Shortening shots build pressure, lengthening shots release it, and a long hold after fast cutting lands like a punchline.

- Protect the hook and the ending. The first two seconds earn the watch, the last shot earns the memory. Spend your best timing there.

- Leave breathing room. A beat of near-stillness after a reveal lets the eye land. Editors who cut everything tight make nothing feel important.

## Time animation to the edit

- Read [animation in and out](references/animation-in-out.md) before timing entrances, exits and transitions against cuts and music.

- Animation enters on the beat or just before it, and settles on the next beat. An entrance that lands between beats feels late even when it is fast.

- Exits anticipate the cut. An element leaving should start its exit before the cut so the cut itself feels like the completion, not an interruption.

- Match velocity across cuts. Incoming movement continues outgoing movement in direction and speed, or deliberately reverses it for contrast. Accidental mismatch reads as a mistake.

- Stagger entrances to the subdivision. Elements arriving on eighth notes feel musical, elements arriving at random offsets feel like loading errors.

## Pace by format

- Read [pacing by format](references/pacing-by-format.md) for reels, real-estate, map animation, spec spots and talking-head work before setting shot lengths.

- State timing in frames and seconds at the delivery frame rate. Give beat numbers for musical cuts, not vague advice to cut on the beat.

## Review like an editor

- Watch muted first. If the rhythm reads without sound, the cutting is structural. Then watch with sound and check the beat lock.

- Name the three rhythm failures when they appear: metronome cutting with uniform lengths, beat-blind cutting that ignores the track, and breathless cutting with no holds.

- Give a direct verdict with frame-level fixes: move this cut two frames earlier to the downbeat, hold this shot one bar longer, start this exit four frames before the cut.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
