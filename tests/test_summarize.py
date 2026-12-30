import csv
import tempfile
import unittest
from pathlib import Path

from lab.summarize import summarize


class SummaryTests(unittest.TestCase):
    def write_samples(self, root, rows, fields=None):
        trial = root / "01-trial"
        trial.mkdir()
        with (trial / "samples.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields or
                                    ["elapsed_s", "work_status", "health", "action"])
            writer.writeheader()
            writer.writerows(rows)

    def test_recomputes_counts_and_observed_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_samples(root, [
                {"elapsed_s": "0", "work_status": "200", "health": "healthy", "action": "observe"},
                {"elapsed_s": "1.2", "work_status": "503", "health": "unhealthy", "action": "observe"},
                {"elapsed_s": "2.5", "work_status": "200", "health": "healthy", "action": "restart"},
            ])
            result = summarize(root)[0]
            self.assertEqual(result["samples"], 3)
            self.assertEqual(result["successful_probes"], 2)
            self.assertEqual(result["failed_or_unavailable_probes"], 1)
            self.assertEqual(result["first_failed_to_next_success_observed_s"], 1.3)
            self.assertEqual(result["controller_restart_decisions"], 1)

    def test_rejects_empty_sample_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_samples(root, [])
            with self.assertRaisesRegex(ValueError, "no sample rows"):
                summarize(root)

    def test_rejects_missing_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_samples(root, [{"elapsed_s": "0"}], ["elapsed_s"])
            with self.assertRaisesRegex(ValueError, "missing sample columns"):
                summarize(root)

    def test_rejects_non_monotonic_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_samples(root, [
                {"elapsed_s": "2", "work_status": "200", "health": "healthy", "action": "observe"},
                {"elapsed_s": "1", "work_status": "200", "health": "healthy", "action": "observe"},
            ])
            with self.assertRaisesRegex(ValueError, "non-monotonic samples"):
                summarize(root)

    def test_rejects_run_without_sample_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "no raw sample files"):
                summarize(Path(tmp))


if __name__ == "__main__":
    unittest.main()
