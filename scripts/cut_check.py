#!/usr/bin/env python3
"""Check a cut list against the beat and rhythm rules.

Usage: cut_check.py <cuts.json>
Input: {"bpm": 120, "fps": 30, "cuts": [0, 45, 90, 150], "duration_frames": 300}
Cuts are frame numbers where shots start. Reports shot lengths,
off-beat cuts, uniform-length metronome cutting and missing holds.
"""
import json
import statistics
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    data = json.load(open(sys.argv[1]))
    bpm, fps = float(data["bpm"]), float(data["fps"])
    cuts = sorted(float(c) for c in data["cuts"])
    duration = float(data.get("duration_frames", cuts[-1] if cuts else 0))
    beat_frames = 60 / bpm * fps

    bounds = cuts + [duration]
    lengths = [b - a for a, b in zip(bounds, bounds[1:]) if b > a]
    print(f"{bpm:.0f} BPM at {fps:.0f} fps: beat = {beat_frames:.1f} frames")
    print("shot lengths in frames:", [int(x) for x in lengths])
    if lengths:
        print(f"average {statistics.mean(lengths):.1f}, longest {max(lengths):.0f}, "
              f"shortest {min(lengths):.0f}")

    issues = []
    for cut in cuts[1:]:
        offset = cut % beat_frames
        distance = min(offset, beat_frames - offset)
        if distance > 3:
            issues.append(f"cut at frame {cut:.0f} sits {distance:.0f} frames off the beat")
    if len(lengths) >= 4 and statistics.pstdev(lengths) < 0.15 * statistics.mean(lengths):
        issues.append("metronome cutting: shot lengths are nearly uniform, vary them on purpose")
    if lengths and max(lengths) < 2 * statistics.median(lengths):
        issues.append("no breathing hold: no shot is twice the median length")
    if lengths and lengths[0] > 2 * fps:
        issues.append("slow hook: first shot runs over two seconds")

    if issues:
        print("issues:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("rhythm checks pass: cuts sit on the beat, lengths vary, a hold exists")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
