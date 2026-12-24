#!/usr/bin/env python3
"""Beat map for cutting and animation timing.

Music mode:
  beat_map.py <bpm> <fps> <seconds> [beats_per_bar]
  beat_map.py 120 29.97 30 --meter 3/4 --offset-frames 12
  beat_map.py 120 30 30 --tempo-change 450:90

No-music mode (narration / natural sound markers instead of a beat):
  beat_map.py --no-music --fps 30 --markers 0,45,90,150

Options:
  --meter N/D          time signature, e.g. 3/4, 6/8, 5/4 (default 4/4).
                       BPM is quarter-note BPM; the beat unit scales with
                       the denominator (6/8 beats are eighth notes).
  --beats-per-bar N    override the meter numerator.
  --offset-frames F    timeline frame of the first beat (the first downbeat),
                       i.e. where the music's beat grid starts. This is not
                       necessarily where the audio file starts: an intro or
                       pickup before the first downbeat belongs in the offset.
  --offset-seconds S   same offset, in seconds.
  --tempo-change F:BPM tempo becomes BPM from the first beat at or after
                       frame F. Repeatable.
  --no-music           no track: map speech/natural-sound markers instead.
  --markers F,F,...    marker frames (breaths, stressed words, sound events).
  --tolerance-frames N cut window around each marker (default 3).

Entrance rule (see references/animation-in-out.md): pick the duration from
the shared duration table, then start = landing beat - duration, so the
settle lands ON the beat. Never start a long entrance a few frames before
the beat and expect it to settle on that same beat.
"""
import argparse

# Shared duration ranges at 30 fps. Owned by twelve-principles-animation
# (references/easing-and-timing.md there); editing-rhythm owns placement
# (which beat the move lands on), not these ranges. Keep the two in sync.
DURATION_TABLE = [
    # name, lo@30, hi@30 (None = floor only), musical unit in beats
    ("pop / micro feedback", 4, 8, 0.5),
    ("slide / UI entrance", 9, 15, 1.0),
    ("title / hero reveal", 18, 30, None),   # musical unit: one bar
    ("stagger offset", 2, 6, 0.5),
    ("hold after reveal", 12, None, None),
    ("camera move", 45, 90, None),
]


def fmt_num(x):
    """29.97 stays 29.97, 30.0 prints as 30. Never round fps away."""
    return f"{x:g}"


def parse_meter(text, parser):
    try:
        num, den = text.split("/")
        num, den = int(num), int(den)
    except (ValueError, AttributeError):
        parser.error(f"--meter must look like 3/4 or 6/8, got {text!r}")
    if num <= 0 or den not in (2, 4, 8, 16):
        parser.error("--meter numerator must be > 0 and denominator one of "
                     f"2/4/8/16, got {text!r}")
    return num, den


def beat_frames_for(bpm, fps, denominator):
    """Frames per beat unit. BPM is quarter notes; 6/8 beats are eighths."""
    return 60.0 / bpm * fps * (4.0 / denominator)


def generate_beats(bpm, fps, denominator, offset_frames, end_frame,
                   tempo_changes):
    """Return [(beat_index, frame_float, bpm_in_effect), ...].

    A tempo change takes effect at the first beat at or after its frame:
    the interval that arrives at that beat still uses the old tempo, the
    intervals after it use the new one.
    """
    changes = sorted(tempo_changes)
    beats = []
    frame = float(offset_frames)
    current_bpm = float(bpm)
    index = 0
    while frame <= end_frame + 1e-9:
        while changes and frame >= changes[0][0] - 1e-9:
            current_bpm = float(changes.pop(0)[1])
        beats.append((index, frame, current_bpm))
        frame += beat_frames_for(current_bpm, fps, denominator)
        index += 1
        if index > 100000:  # sanity stop, never an infinite grid
            break
    return beats


def scaled_range(lo30, hi30, fps):
    scale = fps / 30.0
    lo = max(1, round(lo30 * scale))
    hi = None if hi30 is None else max(lo, round(hi30 * scale))
    return lo, hi


def print_duration_table(fps, beat_frames, beats_per_bar):
    print("suggested animation durations (shared table with "
          "twelve-principles-animation; ranges scaled to this fps):")
    print("  move                  range@fps   musical unit   use")
    slide_use = None
    for name, lo30, hi30, unit_beats in DURATION_TABLE:
        lo, hi = scaled_range(lo30, hi30, fps)
        range_text = f"{lo}-{hi}f" if hi is not None else f">={lo}f"
        if name.startswith("title"):
            unit = beat_frames * beats_per_bar
            unit_text = f"1 bar = {unit:.1f}f"
        elif unit_beats is None:
            unit, unit_text = None, "-"
        else:
            unit = beat_frames * unit_beats
            unit_text = f"{unit_beats:g} beat = {unit:.1f}f"
        if unit is None:
            use_text = f"{lo}f+" if hi is None else f"{lo}-{hi}f (pick in range)"
            use = lo
        else:
            # Musical unit is a guide, the range is the limit: clamp into
            # the range, and never suggest a zero-frame duration.
            use = max(1, round(unit))
            if hi is not None:
                use = min(max(use, lo), hi)
            else:
                use = max(use, lo)
            use_text = f"{use}f"
            if unit < lo:
                use_text += " (unit shorter than range: use the minimum, " \
                            "or span more beats)"
            elif hi is not None and unit > hi:
                use_text += " (unit longer than range: do not stretch the " \
                            "move, start it later)"
        if name.startswith("slide"):
            slide_use = use
        print(f"  {name:22s} {range_text:10s}  {unit_text:14s} {use_text}")
    return slide_use


def run_no_music(args, parser):
    if args.fps_opt is None:
        parser.error("--no-music needs --fps, e.g. --no-music --fps 30 "
                     "--markers 0,45,90")
    if not args.markers:
        parser.error("--no-music needs --markers: comma-separated frames of "
                     "breaths, stressed words or sound events")
    try:
        markers = sorted(float(m) for m in args.markers.split(",") if m.strip())
    except ValueError:
        parser.error("--markers must be comma-separated frame numbers, "
                     f"got {args.markers!r}")
    if not markers or markers[0] < 0:
        parser.error("--markers must contain at least one frame >= 0")
    tol = args.tolerance_frames
    print(f"no-music map at {fmt_num(args.fps_opt)} fps: "
          f"{len(markers)} markers, cut window +/-{tol:g} frames")
    print("marker  frame  cut window      gap to next")
    for i, m in enumerate(markers):
        gap = markers[i + 1] - m if i + 1 < len(markers) else None
        gap_text = f"{gap:.0f}f ({gap / args.fps_opt:.2f}s)" if gap else "-"
        print(f"{i:6d}  {m:5.0f}  {max(0, m - tol):.0f}-{m + tol:.0f}"
              f"          {gap_text}")
    print("cut on a marker (breath, stress, sound event) or declare the cut "
          "expressive; vary shot lengths, keep one breathing hold, and let "
          "entrances settle on a marker: start = marker - duration.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Beat map for cutting and animation timing.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.splitlines()[2:]))
    parser.add_argument("positional", nargs="*",
                        help="music mode: <bpm> <fps> <seconds> [beats_per_bar]")
    parser.add_argument("--meter", default="4/4",
                        help="time signature, e.g. 3/4, 6/8")
    parser.add_argument("--beats-per-bar", type=int, default=None)
    parser.add_argument("--offset-frames", type=float, default=None,
                        help="timeline frame of the first beat/downbeat")
    parser.add_argument("--offset-seconds", type=float, default=None)
    parser.add_argument("--tempo-change", action="append", default=[],
                        metavar="FRAME:BPM",
                        help="tempo becomes BPM from first beat at/after FRAME")
    parser.add_argument("--no-music", action="store_true")
    parser.add_argument("--fps", dest="fps_opt", type=float, default=None,
                        help="frame rate (no-music mode)")
    parser.add_argument("--markers", default=None,
                        help="comma-separated marker frames (no-music mode)")
    parser.add_argument("--tolerance-frames", type=float, default=3)
    args = parser.parse_args(argv)

    if args.no_music:
        return run_no_music(args, parser)

    if len(args.positional) not in (3, 4):
        parser.error("music mode needs <bpm> <fps> <seconds> [beats_per_bar], "
                     "or use --no-music --fps <fps> --markers <frames>")
    try:
        bpm, fps, seconds = (float(args.positional[0]),
                             float(args.positional[1]),
                             float(args.positional[2]))
    except ValueError:
        parser.error("bpm, fps and seconds must be numbers, "
                     f"got {args.positional[:3]}")
    if bpm <= 0 or fps <= 0 or seconds <= 0:
        parser.error("bpm, fps and seconds must all be > 0")
    if fps > 240:
        parser.error(f"fps {fmt_num(fps)} looks wrong; delivery fps is "
                     "usually 23.976-60")

    beats_per_bar, denominator = parse_meter(args.meter, parser)
    if len(args.positional) == 4:
        try:
            beats_per_bar = int(args.positional[3])
        except ValueError:
            parser.error("beats_per_bar must be an integer")
    if args.beats_per_bar is not None:
        beats_per_bar = args.beats_per_bar
    if beats_per_bar <= 0:
        parser.error("beats per bar must be > 0")

    if args.offset_frames is not None and args.offset_seconds is not None:
        parser.error("give only one of --offset-frames and --offset-seconds")
    offset = 0.0
    if args.offset_frames is not None:
        offset = args.offset_frames
    elif args.offset_seconds is not None:
        offset = args.offset_seconds * fps
    if offset < 0:
        parser.error("offset must be >= 0")

    tempo_changes = []
    for spec in args.tempo_change:
        try:
            frame_text, bpm_text = spec.split(":")
            change_frame, change_bpm = float(frame_text), float(bpm_text)
        except ValueError:
            parser.error(f"--tempo-change must look like FRAME:BPM, got {spec!r}")
        if change_frame < 0 or change_bpm <= 0:
            parser.error("--tempo-change frame must be >= 0 and BPM > 0, "
                         f"got {spec!r}")
        tempo_changes.append((change_frame, change_bpm))

    beat_frames = beat_frames_for(bpm, fps, denominator)
    end_frame = offset + seconds * fps
    beats = generate_beats(bpm, fps, denominator, offset, end_frame,
                           tempo_changes)

    print(f"{fmt_num(bpm)} BPM at {fmt_num(fps)} fps, meter "
          f"{beats_per_bar}/{denominator}, first beat at frame {offset:g}: "
          f"one beat = {60.0 / bpm * (4.0 / denominator):.3f}s = "
          f"{beat_frames:.1f} frames")
    print(f"one bar ({beats_per_bar} beats) = "
          f"{beat_frames * beats_per_bar:.1f} frames, "
          f"eighth-note subdivision = {beat_frames / 2:.1f} frames")
    if tempo_changes:
        print("tempo changes: " + ", ".join(
            f"{fmt_num(b)} BPM from first beat at/after frame {f:g}"
            for f, b in sorted(tempo_changes)))
    print("beat  frame  downbeat")
    for index, frame, _bpm in beats:
        mark = "DOWNBEAT" if index % beats_per_bar == 0 else ""
        print(f"{index:4d}  {round(frame):5d}  {mark}")

    slide_use = print_duration_table(fps, beat_frames, beats_per_bar)
    downbeats = [round(f) for i, f, _b in beats if i % beats_per_bar == 0]
    example_land = next((d for d in downbeats if d - slide_use >= 0), None)
    print("entrance rule: start = landing beat - duration, so the settle "
          "lands ON the beat.")
    if example_land is not None:
        print(f"  example: a {slide_use}f slide landing on downbeat frame "
              f"{example_land} starts at frame {example_land - slide_use}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0)
