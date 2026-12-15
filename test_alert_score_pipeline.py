"""Auto-tests for alert_score_pipeline.py. Run:  python -m unittest -v"""
import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import alert_score_pipeline as asp

HERE = os.path.dirname(os.path.abspath(__file__))


def capture(func, *args, inputs=None):
    """Run func, return everything it printed (stripped)."""
    out = io.StringIO()
    if inputs is None:
        with redirect_stdout(out):
            func(*args)
    else:
        with patch("builtins.input", side_effect=inputs), redirect_stdout(out):
            func(*args)
    return out.getvalue().strip()


# ---------------------------------------------------------------------------
# Tests that need real files run inside a throwaway folder
# ---------------------------------------------------------------------------
class TempDirCase(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        os.chdir(self.tmp)

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)

    def make(self, name, text):
        with open(name, "w") as f:
            f.write(text)


# ---------------------------------------------------------------------------
# load_alert_scores()
# ---------------------------------------------------------------------------
class TestLoad(TempDirCase):
    def test_valid_rows(self):
        self.make("a.csv", "web-01,78.0\ndb-01,90.0\nvpn-01,97.0\n")
        self.assertEqual(asp.load_alert_scores("a.csv"), [78.0, 90.0, 97.0])

    def test_missing_file_returns_empty_list(self):
        self.assertEqual(asp.load_alert_scores("missing.csv"), [])

    def test_filters_out_of_range_and_non_numeric(self):
        self.make("a.csv", "a,85.0\nb,-5.0\nc,110.0\nd,abc\ne,72.0\nf,0.0\ng,100.0\n")
        self.assertEqual(asp.load_alert_scores("a.csv"), [85.0, 72.0, 0.0, 100.0])

    def test_sample_file(self):
        shutil.copy(os.path.join(HERE, "alerts.csv"), "alerts.csv")
        self.assertEqual(len(asp.load_alert_scores("alerts.csv")), 10)


# ---------------------------------------------------------------------------
# calculate_statistics()
# ---------------------------------------------------------------------------
class TestStats(unittest.TestCase):
    def values(self, out):
        # one statistic per line; labels and wording are up to you
        return [l for l in out.splitlines() if l.strip()]

    def test_values_and_format(self):
        lines = self.values(capture(asp.calculate_statistics, [78.0, 90.0, 90.0, 97.0]))
        self.assertEqual(len(lines), 5, "print 5 lines: count, mean, highest, lowest, mode")
        for line, want in zip(lines, ["4", "88.75", "97.00", "78.00", "90.00"]):
            self.assertIn(want, line, f"expected {want} in: {line!r}")

    def test_mode_tie_first_wins(self):
        lines = self.values(capture(asp.calculate_statistics, [60.0, 70.0, 70.0, 60.0]))
        self.assertIn("60.00", lines[-1], "mode tie: the first value seen (60) wins")

    def test_empty(self):
        out = capture(asp.calculate_statistics, [])
        self.assertTrue(out, "print a message for an empty list")
        self.assertEqual(len(self.values(out)), 1, "only the message, no stats, for an empty list")


# ---------------------------------------------------------------------------
# find_longest_streak()
# ---------------------------------------------------------------------------
class TestStreak(unittest.TestCase):
    def check(self, data, score, count):
        out = capture(asp.find_longest_streak, data)
        self.assertLessEqual(len(out.splitlines()), 2, "print the score and count (1 or 2 lines): " + out)
        self.assertIn(score, out, f"expected score {score} in: {out!r}")
        self.assertRegex(out, rf"\b{count}\b", f"expected streak count {count} in: {out!r}")

    def test_streak_in_middle(self):
        self.check([90.0, 90.0, 85.0, 85.0, 85.0, 90.0], "85", 3)

    def test_streak_at_end(self):
        # catches forgetting to check the final run after the loop
        self.check([50.0, 60.0, 70.0, 70.0], "70", 2)

    def test_non_adjacent_repeats_dont_count(self):
        self.check([80.0, 90.0, 80.0, 90.0, 80.0], "80", 1)

    def test_single_item(self):
        self.check([42.0], "42", 1)

    def test_empty(self):
        out = capture(asp.find_longest_streak, [])
        self.assertTrue(out, "print a message for an empty list")


# ---------------------------------------------------------------------------
# apply_adjustment()
# ---------------------------------------------------------------------------
class TestAdjust(unittest.TestCase):
    def test_adds_and_caps(self):
        scores = [78.0, 90.0, 97.0]
        out = capture(asp.apply_adjustment, scores, inputs=["5"])
        self.assertEqual(scores, [83.0, 95.0, 100.0])
        self.assertTrue(out, "print a success message")

    def test_non_numeric_input_no_crash_no_change(self):
        scores = [78.0, 90.0]
        out = capture(asp.apply_adjustment, scores, inputs=["abc"])
        self.assertEqual(scores, [78.0, 90.0])
        self.assertTrue(out, "print an error message for non-numeric input")
        self.assertNotIn("successfully", out)

    def test_negative_input_no_change(self):
        scores = [78.0, 90.0]
        out = capture(asp.apply_adjustment, scores, inputs=["-3"])
        self.assertEqual(scores, [78.0, 90.0])
        self.assertTrue(out, "print an error message for a negative amount")
        self.assertNotIn("successfully", out)


# ---------------------------------------------------------------------------
# save_scores()
# ---------------------------------------------------------------------------
class TestSave(TempDirCase):
    def test_file_contents(self):
        asp.save_scores([83.0, 95.0, 100.0])
        with open("adjusted_scores.txt") as f:
            lines = [l for l in f.read().split("\n") if l.strip()]
        # line 1 is a header (your wording); then one score per line
        self.assertEqual(lines[1:], ["83.0", "95.0", "100.0"])


# ---------------------------------------------------------------------------
# main(): full pipeline
# ---------------------------------------------------------------------------
class TestMain(TempDirCase):
    def test_full_run(self):
        shutil.copy(os.path.join(HERE, "alerts.csv"), "alerts.csv")
        out = capture(asp.main, inputs=["alerts.csv", "5"])
        # values must appear; wording is yours
        self.assertIn("80.30", out, "mean (2 decimals) should be printed")
        self.assertIn("90", out)
        self.assertTrue(out.strip().splitlines()[-1], "print a final 'saved' message")
        with open("adjusted_scores.txt") as f:
            lines = [l for l in f.read().split("\n") if l.strip()]
        self.assertEqual(lines[1:], ["95.0", "95.0", "95.0", "90.0",
                                     "90.0", "85.0", "70.0", "100.0", "45.0", "83.0"])


if __name__ == "__main__":
    unittest.main(verbosity=2)