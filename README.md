# Editing Rhythm

A Claude skill for professional editing rhythm: where to cut, how long to hold, when animation enters and exits, and how cuts and motion lock to the music beat.

Knowing animation principles is not enough to be an editor. The animator builds movement inside a shot; the editor builds the rhythm of the whole film.

## What is inside
- `SKILL.md` — the method: find the pulse, cut with intention, time animation to the edit, pace by format, review like an editor.
- `references/editing-grammar.md` — cut types, continuity the eye checks, shot-length logic.
- `references/rhythm-and-music.md` — beat structure, cutting to music, cutting without music, tempo by feeling.
- `references/animation-in-out.md` — entrances that settle on the beat, exits that anticipate the cut, transitions, titles and holds.
- `references/pacing-by-format.md` — short-form reel, real-estate reel, map animation, spec spot, talking head, product film.
- `scripts/beat_map.py` — beat frames, downbeats and suggested animation durations from BPM and frame rate.
- `scripts/cut_check.py` — gate for a cut list: off-grid cuts (eighth notes are on-grid, declared expressive cuts allowed), metronome cutting, missing holds. Exit 0 pass, 1 issues, 2 unreadable input.
- `examples/` — golden cut_check inputs (passing, failing, no-music).
- `tests/` — `python3 -m unittest discover -s tests` from the skill folder.

## Install
```bash
npx skills add Saadat515/editing-rhythm -g -a claude-code
```

## Scripts
```bash
python3 scripts/beat_map.py 120 29.97 60 --meter 3/4 --offset-frames 12
python3 scripts/beat_map.py --no-music --fps 30 --markers 0,45,90,150
python3 scripts/cut_check.py examples/cut_check.example.json
```

## License
MIT
