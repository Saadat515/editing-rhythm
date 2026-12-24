#!/usr/bin/env python3
"""Check a cut list against the beat and rhythm rules. This is a gate:
exit 0 = pass, exit 1 = issues found, exit 2 = unreadable input.

Usage: cut_check.py <cuts.json>     (see examples/ for golden inputs)

Input schema (music mode):
{
  "mode": "music",               // or "no-music" (default: music if bpm given)
  "bpm": 120,                    // quarter-note BPM of the track
  "fps": 29.97,                  // delivery fps, never rounded
  "offset_frames": 12,           // timeline frame of first beat/downbeat
                                 // (or "offset_seconds": 0.4)
  "meter": "3/4",                // or "beats_per_bar": 3 (default 4/4)
  "tempo_changes": [{"frame": 450, "bpm": 90}],
  "subdivision": 2,              // grid per beat: 1=beats, 2=eighths (default),
                                 // 4=sixteenths. Eighth-note cuts are on-grid.
  "tolerance_frames": 2,         // how far off-grid still counts as on it
                                 // (default: min(3, quarter of grid spacing))
  "format": "reel",              // reel|real-estate|map|product|spec-spot|
                                 // talking-head (sets the hook allowance)
  "cuts": [0, 30, {"frame": 77, "intent": "expressive"}],
  "duration_frames": 300,
  "declared": {"no_hold": "reason", "slow_hook": "reason",
               "uniform": "reason"}
}

Cuts are frame numbers where shots start. A cut may carry an intent:
  "expressive" / "offbeat"  deliberate off-grid cut (not an issue)
  "hold" / "hook"           declared pacing intent for that shot
Piece-level intent goes in "declared": a declared exception is reported
as a note with its reason, never silently dropped and never an issue.

No-music mode: drop bpm, give "markers": [frames of breaths, stressed
words, sound events]. Cuts are checked against markers instead of a beat
grid. With no markers, alignment is reported as unchecked (a note), and
the length/hold/hook checks still gate.

Where BPM and offset come from: track metadata or a DAW/analysis tool,
verified by counting beats against the waveform; the offset is the
timeline frame of the first downbeat, measured on the waveform transient,
not assumed to be frame 0. See references/rhythm-and-music.md.
"""
import argparse
import json
import statistics
import sys

CUT_INTENTS = {"expressive", "offbeat", "hold", "hook"}
DECLARED_KEYS = {"no_hold", "slow_hook", "uniform"}
HOOK_SECONDS = {  # first-shot allowance by format
    "reel": 2.0, "real-estate": 2.0, "map": 2.0, "product": 2.0,
    "talking-head": 3.0, "spec-spot": 4.0,
}


class InputError(Exception):
    pass


def fmt_num(x):
    """29.97 stays 29.97, 30.0 prints as 30. Never round fps away."""
    return f"{x:g}"


def need_number(data, key, required=True, default=None):
    value = data.get(key, default)
    if value is None:
        if required:
            raise InputError(f"missing required field {key!r}")
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"field {key!r} must be a number, got {value!r}")
    return float(value)


def parse_cuts(raw):
    if not isinstance(raw, list) or not raw:
        raise InputError("field 'cuts' must be a non-empty list of frames "
                         "or {frame, intent} objects")
    cuts = []
    for entry in raw:
        if isinstance(entry, (int, float)) and not isinstance(entry, bool):
            cuts.append((float(entry), None))
        elif isinstance(entry, dict) and "frame" in entry:
            frame = entry["frame"]
            if isinstance(frame, bool) or not isinstance(frame, (int, float)):
                raise InputError(f"cut frame must be a number, got {frame!r}")
            intent = entry.get("intent")
            if intent is not None and intent not in CUT_INTENTS:
                raise InputError(
                    f"unknown cut intent {intent!r}; allowed: "
                    + ", ".join(sorted(CUT_INTENTS)))
            cuts.append((float(frame), intent))
        else:
            raise InputError(f"each cut must be a frame number or an object "
                             f"with 'frame', got {entry!r}")
    for frame, _intent in cuts:
        if frame < 0:
            raise InputError(f"cut frame must be >= 0, got {frame:g}")
    return sorted(cuts)


def parse_meter(data):
    beats_per_bar, denominator = 4, 4
    meter = data.get("meter")
    if meter is not None:
        try:
            num, den = str(meter).split("/")
            beats_per_bar, denominator = int(num), int(den)
        except ValueError:
            raise InputError(f"field 'meter' must look like '3/4' or '6/8', "
                             f"got {meter!r}")
        if beats_per_bar <= 0 or denominator not in (2, 4, 8, 16):
            raise InputError(f"invalid meter {meter!r}: numerator > 0, "
                             "denominator one of 2/4/8/16")
    if "beats_per_bar" in data:
        value = need_number(data, "beats_per_bar")
        if value <= 0 or value != int(value):
            raise InputError("field 'beats_per_bar' must be a positive integer")
        beats_per_bar = int(value)
    return beats_per_bar, denominator


def parse_tempo_changes(data):
    raw = data.get("tempo_changes", [])
    if not isinstance(raw, list):
        raise InputError("field 'tempo_changes' must be a list of "
                         "{frame, bpm} objects")
    changes = []
    for entry in raw:
        if not isinstance(entry, dict) or "frame" not in entry \
                or "bpm" not in entry:
            raise InputError("each tempo change must be an object with "
                             f"'frame' and 'bpm', got {entry!r}")
        frame, bpm = entry["frame"], entry["bpm"]
        if isinstance(frame, bool) or not isinstance(frame, (int, float)) \
                or isinstance(bpm, bool) or not isinstance(bpm, (int, float)):
            raise InputError(f"tempo change frame/bpm must be numbers, "
                             f"got {entry!r}")
        if frame < 0 or bpm <= 0:
            raise InputError(f"tempo change frame must be >= 0 and bpm > 0, "
                             f"got {entry!r}")
        changes.append((float(frame), float(bpm)))
    return sorted(changes)


def beat_grid(bpm, fps, denominator, offset, tempo_changes, end_frame,
              subdivision):
    """All on-grid frames: beats (with tempo changes) split by subdivision.

    A tempo change takes effect at the first beat at or after its frame,
    matching beat_map.py.
    """
    def interval(b):
        return 60.0 / b * fps * (4.0 / denominator)

    changes = list(tempo_changes)
    beats = []
    frame, current_bpm = float(offset), float(bpm)
    # Generate a little past the end so the last cut has a nearest point.
    limit = end_frame + interval(current_bpm) * 2
    while frame <= limit and len(beats) < 100000:
        while changes and frame >= changes[0][0] - 1e-9:
            current_bpm = changes.pop(0)[1]
        beats.append(frame)
        frame += interval(current_bpm)
    grid = []
    for a, b in zip(beats, beats[1:]):
        for k in range(subdivision):
            grid.append(a + (b - a) * k / subdivision)
    if beats:
        grid.append(beats[-1])
    return sorted(grid)


def nearest(grid, frame):
    best = min(grid, key=lambda g: abs(g - frame))
    return best, abs(best - frame)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check a cut list against the beat and rhythm rules. "
                    "Exit 0 pass, 1 issues, 2 unreadable input.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.splitlines()[4:]))
    parser.add_argument("cuts_json", help="path to the cut-list JSON file")
    args = parser.parse_args(argv)

    try:
        with open(args.cuts_json) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        print(f"error: no such file: {args.cuts_json}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: {args.cuts_json} is not valid JSON: {exc}",
              file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read {args.cuts_json}: {exc}", file=sys.stderr)
        return 2

    try:
        if not isinstance(data, dict):
            raise InputError("top level must be a JSON object")
        fps = need_number(data, "fps")
        if fps <= 0:
            raise InputError("field 'fps' must be > 0")
        mode = data.get("mode") or ("music" if "bpm" in data else "no-music")
        if mode not in ("music", "no-music"):
            raise InputError(f"field 'mode' must be 'music' or 'no-music', "
                             f"got {mode!r}")
        cuts = parse_cuts(data.get("cuts"))
        tolerance = need_number(data, "tolerance_frames", required=False)
        if tolerance is not None and tolerance < 0:
            raise InputError("field 'tolerance_frames' must be >= 0")
        fmt = data.get("format", "reel")
        if fmt not in HOOK_SECONDS:
            raise InputError(f"unknown format {fmt!r}; allowed: "
                             + ", ".join(sorted(HOOK_SECONDS)))
        declared = data.get("declared", {})
        if not isinstance(declared, dict):
            raise InputError("field 'declared' must be an object of "
                             "exception -> reason")
        unknown = set(declared) - DECLARED_KEYS
        if unknown:
            raise InputError(f"unknown declared exception(s) "
                             f"{sorted(unknown)}; allowed: "
                             + ", ".join(sorted(DECLARED_KEYS)))
        duration = need_number(data, "duration_frames", required=False)
        if duration is not None and duration < cuts[-1][0]:
            raise InputError("field 'duration_frames' is before the last cut")

        issues, notes = [], []

        # ---- alignment grid ---------------------------------------------
        grid, grid_name = None, None
        if mode == "music":
            bpm = need_number(data, "bpm")
            if bpm <= 0:
                raise InputError("field 'bpm' must be > 0")
            beats_per_bar, denominator = parse_meter(data)
            if "offset_frames" in data and "offset_seconds" in data:
                raise InputError("give only one of 'offset_frames' and "
                                 "'offset_seconds'")
            offset = need_number(data, "offset_frames",
                                 required=False, default=0)
            if "offset_seconds" in data:
                offset = need_number(data, "offset_seconds") * fps
            if offset < 0:
                raise InputError("offset must be >= 0")
            subdivision = need_number(data, "subdivision",
                                      required=False, default=2)
            if subdivision not in (1, 2, 3, 4, 6, 8):
                raise InputError("field 'subdivision' must be one of "
                                 "1, 2, 3, 4, 6, 8")
            subdivision = int(subdivision)
            tempo_changes = parse_tempo_changes(data)
            end = duration if duration is not None else cuts[-1][0]
            grid = beat_grid(bpm, fps, denominator, offset, tempo_changes,
                             end, subdivision)
            beat_frames = 60.0 / bpm * fps * (4.0 / denominator)
            if tolerance is None:
                tolerance = min(3.0, max(1.0, beat_frames / subdivision / 4))
            grid_name = {1: "beat", 2: "eighth-note", 4: "sixteenth-note"}.get(
                subdivision, f"1/{subdivision}-beat")
            print(f"{fmt_num(bpm)} BPM at {fmt_num(fps)} fps, meter "
                  f"{beats_per_bar}/{denominator}, first beat at frame "
                  f"{offset:g}: beat = {beat_frames:.1f} frames, "
                  f"{grid_name} grid, tolerance +/-{tolerance:.1f}f")
            if tempo_changes:
                print("tempo changes: " + ", ".join(
                    f"{fmt_num(b)} BPM from first beat at/after frame {f:g}"
                    for f, b in tempo_changes))
            spacing = beat_frames / subdivision
            if tolerance >= spacing / 2:
                notes.append(
                    f"tolerance {tolerance:.1f}f is at least half the "
                    f"{grid_name} spacing ({spacing:.1f}f): every cut "
                    "counts as on-grid, alignment check is toothless")
        else:
            if tolerance is None:
                tolerance = 3.0
            markers = data.get("markers")
            if markers is not None:
                if not isinstance(markers, list) or not markers or any(
                        isinstance(m, bool) or not isinstance(m, (int, float))
                        for m in markers):
                    raise InputError("field 'markers' must be a non-empty "
                                     "list of frame numbers")
                grid = sorted(float(m) for m in markers)
                grid_name = "marker"
                print(f"no-music at {fmt_num(fps)} fps: {len(grid)} markers "
                      f"(breaths/stresses/sound events), "
                      f"tolerance +/-{tolerance:.1f}f")
            else:
                print(f"no-music at {fmt_num(fps)} fps: no markers given")
                notes.append("alignment unchecked: no markers supplied, so "
                             "only shot-length/hold/hook checks ran. Add "
                             "'markers' (breath/stress/sound-event frames) "
                             "to check cuts against the narration")

        # ---- shot lengths -------------------------------------------------
        frames = [f for f, _i in cuts]
        if duration is not None:
            bounds = frames + [duration]
            lengths = [b - a for a, b in zip(bounds, bounds[1:])]
        else:
            lengths = [b - a for a, b in zip(frames, frames[1:])]
            notes.append("no duration_frames: last shot length unknown, "
                         "excluded from length checks")
        print("shot lengths in frames:", [round(x) for x in lengths])
        if lengths:
            print(f"average {statistics.mean(lengths):.1f}, "
                  f"longest {max(lengths):.0f}, shortest {min(lengths):.0f}")
        for (frame, _i), length in zip(cuts, lengths):
            if length <= 0:
                issues.append(f"zero-length shot at frame {frame:.0f}: "
                              "duplicate or out-of-order cut")

        # ---- off-grid cuts (first cut is the opening, not checked) -------
        if grid:
            for frame, intent in cuts[1:]:
                point, distance = nearest(grid, frame)
                if distance > tolerance:
                    if intent in ("expressive", "offbeat"):
                        notes.append(
                            f"cut at frame {frame:.0f} is {distance:.0f}f "
                            f"off the {grid_name} grid (nearest "
                            f"{point:.0f}) - declared {intent}, allowed")
                    else:
                        issues.append(
                            f"cut at frame {frame:.0f} sits {distance:.0f} "
                            f"frames off the {grid_name} grid (nearest "
                            f"{point:.0f}); move it, or declare it "
                            "\"expressive\" if the off-beat cut is the point")

        # ---- pacing rules, with declared intent --------------------------
        positive = [x for x in lengths if x > 0]
        if len(positive) >= 4 and statistics.pstdev(positive) \
                < 0.15 * statistics.mean(positive):
            msg = ("metronome cutting: shot lengths are nearly uniform, "
                   "vary them on purpose")
            if "uniform" in declared:
                notes.append(f"{msg} - declared uniform: {declared['uniform']}")
            else:
                issues.append(msg)
        if positive and max(positive) < 2 * statistics.median(positive):
            msg = "no breathing hold: no shot is twice the median length"
            if "no_hold" in declared:
                notes.append(f"{msg} - declared no_hold: "
                             f"{declared['no_hold']}")
            elif any(intent == "hold" for _f, intent in cuts):
                notes.append(f"{msg} - a shot is declared \"hold\"; check "
                             "it really reads as the breathing hold")
            else:
                issues.append(msg + " (or declare \"no_hold\" with a reason "
                                    "if the format wants none)")
        hook_limit = HOOK_SECONDS[fmt] * fps
        if positive and lengths and lengths[0] > hook_limit:
            msg = (f"slow hook: first shot runs {lengths[0] / fps:.1f}s, "
                   f"over the {HOOK_SECONDS[fmt]:g}s {fmt} allowance")
            if "slow_hook" in declared:
                notes.append(f"{msg} - declared slow_hook: "
                             f"{declared['slow_hook']}")
            elif cuts and cuts[0][1] == "hook":
                notes.append(f"{msg} - first shot declared \"hook\"; the "
                             "slow open is intentional")
            else:
                issues.append(msg + " (or declare \"slow_hook\" with a "
                                    "reason if the slow open is the point)")
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if notes:
        print("notes:")
        for note in notes:
            print(f"  - {note}")
    if issues:
        print("issues:")
        for issue in issues:
            print(f"  - {issue}")
        print(f"FAIL: {len(issues)} rhythm issue(s)")
        return 1
    print("PASS: cuts sit on the grid (or are declared expressive), "
          "lengths vary, a hold exists or is declared")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0)
