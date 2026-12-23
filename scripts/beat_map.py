#!/usr/bin/env python3
"""Beat map for cutting and animation timing.

Usage: beat_map.py <bpm> <fps> <seconds> [beats_per_bar]
Prints beat frames, downbeats, eighth-note subdivisions and
suggested entrance durations that fill musical units.
"""
import sys


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    bpm, fps, seconds = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    per_bar = int(sys.argv[4]) if len(sys.argv) > 4 else 4

    beat_sec = 60 / bpm
    beat_frames = beat_sec * fps
    total_beats = int(seconds / beat_sec)

    print(f"{bpm:.0f} BPM at {fps:.0f} fps: one beat = {beat_sec:.3f}s = {beat_frames:.1f} frames")
    print(f"one bar ({per_bar} beats) = {beat_frames * per_bar:.0f} frames, "
          f"eighth note = {beat_frames / 2:.1f} frames")
    print("beat  frame  downbeat")
    for i in range(total_beats + 1):
        frame = round(i * beat_frames)
        mark = "DOWNBEAT" if i % per_bar == 0 else ""
        print(f"{i:4d}  {frame:5d}  {mark}")
    print("suggested animation durations:")
    print(f"  pop entrance, half beat: {beat_frames / 2:.0f} frames")
    print(f"  slide entrance, one beat: {beat_frames:.0f} frames")
    print(f"  hero reveal, one bar: {beat_frames * per_bar:.0f} frames")
    print(f"  stagger offset, eighth note: {beat_frames / 2:.0f} frames")
    print("start entrances 2 to 4 frames before the beat so the settle lands on it")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
