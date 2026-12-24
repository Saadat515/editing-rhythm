#!/usr/bin/env python3
"""Tests for beat_map.py and cut_check.py. Run from the skill folder:
python3 -m unittest discover -s tests -v
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEAT_MAP = ROOT / "scripts" / "beat_map.py"
CUT_CHECK = ROOT / "scripts" / "cut_check.py"


def run(script, *args):
    return subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True)


def check(data):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(data, fh)
        path = fh.name
    return run(CUT_CHECK, path)


class BeatMap(unittest.TestCase):
    def test_help(self):
        r = run(BEAT_MAP, "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("--tempo-change", r.stdout)
        self.assertIn("--no-music", r.stdout)

    def test_entrance_start_is_landing_minus_duration(self):
        # 90 BPM @30fps: beat=20f, but slide clamps to the 9-15f range.
        r = run(BEAT_MAP, "90", "30", "8")
        self.assertEqual(r.returncode, 0)
        self.assertRegex(r.stdout, r"slide / UI entrance\s+9-15f\s+1 beat = 20\.0f\s+15f")
        self.assertRegex(r.stdout, r"stagger offset\s+2-6f\s+0\.5 beat = 10\.0f\s+6f")
        m = re.search(r"a (\d+)f slide landing on downbeat frame (\d+) "
                      r"starts at frame (\d+)", r.stdout)
        self.assertIsNotNone(m)
        dur, land, start = (int(x) for x in m.groups())
        self.assertEqual(start, land - dur)

    def test_fps_not_rounded_and_meter_and_offset(self):
        r = run(BEAT_MAP, "120", "29.97", "4",
                "--meter", "3/4", "--offset-frames", "12")
        self.assertEqual(r.returncode, 0)
        self.assertIn("29.97 fps", r.stdout)
        self.assertIn("meter 3/4", r.stdout)
        # First downbeat at the offset, next one 3 beats later (~45f).
        self.assertRegex(r.stdout, r"(?m)^\s*0\s+12\s+DOWNBEAT")
        self.assertRegex(r.stdout, r"(?m)^\s*3\s+57\s+DOWNBEAT")

    def test_tempo_change(self):
        r = run(BEAT_MAP, "120", "30", "20", "--tempo-change", "300:60")
        self.assertEqual(r.returncode, 0)
        # Beat at 300, then 60 BPM spacing = 30f.
        self.assertRegex(r.stdout, r"(?m)^\s*20\s+300\s+DOWNBEAT")
        self.assertRegex(r.stdout, r"(?m)^\s*21\s+330\s*$")

    def test_no_zero_frame_durations_at_high_tempo(self):
        r = run(BEAT_MAP, "2000", "24", "1")
        self.assertEqual(r.returncode, 0)
        # No suggested duration may be zero frames.
        self.assertNotRegex(r.stdout, r"(?<=\s)0f(?=[\s(])")

    def test_no_music_markers(self):
        r = run(BEAT_MAP, "--no-music", "--fps", "30",
                "--markers", "0,45,90,150")
        self.assertEqual(r.returncode, 0)
        self.assertIn("no-music map", r.stdout)
        self.assertIn("42-48", r.stdout)

    def test_bad_input_is_readable(self):
        r = run(BEAT_MAP, "fast", "30", "8")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        r = run(BEAT_MAP, "--no-music", "--fps", "30")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--markers", r.stderr)


class CutCheck(unittest.TestCase):
    def test_help(self):
        r = run(CUT_CHECK, "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("expressive", r.stdout)
        self.assertIn("tempo_changes", r.stdout)

    def test_golden_examples(self):
        cases = {"cut_check.example.json": 0,
                 "cut_check.issues.json": 1,
                 "cut_check.no-music.json": 0}
        for name, expected in cases.items():
            r = run(CUT_CHECK, str(ROOT / "examples" / name))
            self.assertEqual(r.returncode, expected, f"{name}: {r.stdout}")

    def test_gate_exit_codes(self):
        bad = check({"bpm": 120, "fps": 30, "cuts": [0, 41, 82, 123],
                     "duration_frames": 164})
        self.assertEqual(bad.returncode, 1)
        self.assertIn("FAIL", bad.stdout)
        good = check({"bpm": 120, "fps": 30, "cuts": [0, 30, 75, 105, 180],
                      "duration_frames": 270})
        self.assertEqual(good.returncode, 0, good.stdout)

    def test_eighth_note_cut_is_on_grid(self):
        # 120 BPM @30: beat 15f, eighth grid points every 7.5f; 38 ~ 37.5.
        r = check({"bpm": 120, "fps": 30, "cuts": [0, 38, 90, 150],
                   "duration_frames": 270})
        self.assertEqual(r.returncode, 0, r.stdout)
        # Same cut with subdivision 1 (beats only) must fail.
        r = check({"bpm": 120, "fps": 30, "subdivision": 1,
                   "cuts": [0, 38, 90, 150], "duration_frames": 270})
        self.assertEqual(r.returncode, 1)

    def test_expressive_cut_declared(self):
        base = {"bpm": 120, "fps": 30, "duration_frames": 270}
        r = check({**base, "cuts": [0, 41, 90, 150]})
        self.assertEqual(r.returncode, 1)
        r = check({**base, "cuts": [0, {"frame": 41, "intent": "expressive"},
                                    90, 150]})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("declared expressive", r.stdout)

    def test_declared_hold_and_hook_exceptions(self):
        data = {"mode": "no-music", "fps": 30, "format": "reel",
                "markers": [0, 90, 150, 210, 330],
                "cuts": [0, 90, 150, 210], "duration_frames": 330}
        self.assertEqual(check(data).returncode, 1)  # slow hook + no hold
        data["declared"] = {"slow_hook": "brand open",
                            "no_hold": "continuous move"}
        r = check(data)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("declared slow_hook", r.stdout)

    def test_offset_meter_tempo_change(self):
        # 3/4, first beat at 12, 120 BPM @29.97 (beat ~15f), tempo drops
        # to 60 BPM at frame 102. Cuts sit on the resulting grid.
        r = check({"bpm": 120, "fps": 29.97, "offset_frames": 12,
                   "meter": "3/4",
                   "tempo_changes": [{"frame": 102, "bpm": 60}],
                   "cuts": [0, 42, 102, 162], "duration_frames": 282})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("29.97 fps", r.stdout)
        self.assertIn("meter 3/4", r.stdout)

    def test_no_music_without_markers_is_honest(self):
        r = check({"mode": "no-music", "fps": 30,
                   "cuts": [0, 30, 75, 105, 180], "duration_frames": 270})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("alignment unchecked", r.stdout)

    def test_bad_inputs_exit_2_without_traceback(self):
        r = run(CUT_CHECK, "/nonexistent/cuts.json")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        for data in ({"fps": 30, "cuts": []},
                     {"mode": "music", "fps": 30, "cuts": [0]},
                     {"bpm": 120, "fps": 30, "meter": "banana",
                      "cuts": [0, 30]},
                     {"bpm": 120, "fps": 30,
                      "cuts": [0, {"frame": 30, "intent": "vibes"}]}):
            r = check(data)
            self.assertEqual(r.returncode, 2, f"{data}: {r.stdout}{r.stderr}")
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
