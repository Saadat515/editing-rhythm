# Rhythm and music

## Where BPM and the beat offset come from
Never invent a grid. Before mapping beats, establish both numbers from the track itself:

- **BPM**: from the track's metadata, the DAW/session tempo, or a beat-analysis tool — then verify by counting: tap or count 8 beats against the waveform and check the elapsed time matches 8 × 60/BPM seconds. Half-time/double-time readings are the common error; if cuts feel right on every other beat, the BPM is probably doubled.
- **Offset**: the timeline frame of the first downbeat, measured on the waveform transient where the first bar actually lands. It is not automatically frame 0 and not where the audio file starts: intros, pickups and fade-ins sit before it. Pass it as `--offset-frames` (beat_map) or `offset_frames` (cut_check).
- **Meter**: confirm the time signature by counting beats between downbeats (3/4, 6/8, 5/4 all occur in library music). BPM here is quarter-note BPM; in 6/8 the beat unit is an eighth note. Pass `--meter 3/4` or `"meter": "6/8"`.
- **Tempo changes**: if the track speeds up, slows down or has a ritardando into the ending, mark each change as frame:BPM (`--tempo-change 450:90`, or `tempo_changes` in cut_check). A change takes effect at the first beat at or after its frame. A grid that drifts late in the piece usually means a missed tempo change or a wrong BPM, not sloppy cutting.

## Beat structure
- Tempo in BPM gives seconds per beat: 60 divided by BPM. At 120 BPM a beat is half a second, 15 frames at 30 fps, 14.985 frames at 29.97 fps — keep the exact fps, never round 29.97 to 30, or the grid drifts seconds over a long piece.
- Bars group beats, usually four. Downbeats start bars and carry the strongest cuts and reveals.
- Subdivisions, eighth and sixteenth notes, carry small entrances, text pops and deliberate off-beat cuts. An eighth-note cut is on the grid, not off the beat.
- Phrases group bars, usually four or eight. Structure changes, new sections and big reveals belong on phrase boundaries.

## Cutting to music
- Cut on the beat for energy, on the eighth before it for urgency, just after for laid-back confidence. Two frames early at 30 fps reads intentional, six frames off any grid point reads sloppy — unless the cut is declared expressive (below).
- Not every beat needs a cut. Cutting every beat is a metronome. Cut on selected beats and let movement inside the shot carry the others.
- Accents in the track, a drop, a fill, a silence, are gifts. Save the best visual event for the best musical event.
- Silence before a hit multiplies the hit. Mute or dip one beat before a reveal.
- **Expressive cuts**: a cut deliberately off every grid point — against the music for shock, comedy, or a story turn — is a choice, not an error. Declare it (`{"frame": 112, "intent": "expressive"}` in cut_check) so the gate reports it as intent. Undeclared and off-grid is the failure; declared and off-grid is editing.

## Cutting without music
No track does not mean no rhythm, and it does not mean no tooling:

- Narration cadence is the tempo. Mark the frames of breaths, sentence turns and stressed words from the transcript or waveform; those markers are the grid. Cut on them, and let entrances settle on a stressed word: start = marker − duration.
- Natural sound, footsteps, doors, waves, carries its own beat. Mark those events the same way.
- Map it: `python3 scripts/beat_map.py --no-music --fps 30 --markers 0,45,90,150` prints each marker's cut window and the gaps between them. Check a cut list with cut_check `"mode": "no-music"` and the same markers; without markers it says alignment is unchecked rather than pretending.
- Internal rhythm: shot lengths themselves form a pattern the viewer learns, then one broken length creates emphasis. The length, hold and hook checks still apply without music; a missing hold or slow open can be declared with a reason when the format wants it (calm spec spot, continuous camera move).

## Tempo by feeling
- 60 to 80 BPM: calm, premium, emotional. Long holds, slow camera.
- 90 to 110 BPM: confident, lifestyle, real estate. Steady cuts on bars.
- 120 to 140 BPM: energetic, social, product. Cuts on beats, entrances landing on eighths.
- Above 140 BPM: urgency and comedy. Short shots, jump cuts, but protect readability — entrance durations stay inside the shared table (see [animation in and out](animation-in-out.md)); span beats rather than crushing moves.
