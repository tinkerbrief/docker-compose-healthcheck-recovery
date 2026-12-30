import csv
import json
import tempfile
import unittest
from pathlib import Path

from lab.summarize import CASES, REQUIRED, summarize, validate_matrix


class SummaryTests(unittest.TestCase):
    def write_samples(self, root, rows, fields=None):
        trial = root / "01-healthy"
        trial.mkdir()
        with (trial / "samples.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields or REQUIRED)
            writer.writeheader()
            writer.writerows(rows)
        (trial / "result.json").write_text(json.dumps({"case": "healthy", "repeat": 1,
                                                        "sample_count": len(rows), "status": "passed",
                                                        "cleanup": "passed"}))

    def test_recomputes_counts_and_observed_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_samples(root, [self.row(1, "healthy", 0, 200, "healthy"),
                                      self.row(1, "healthy", 1.2, 503, "unhealthy"),
                                      self.row(1, "healthy", 2.5, 200, "healthy", "restart")])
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
                self.row(1, "healthy", 2, 200, "healthy"), self.row(1, "healthy", 1, 200, "healthy"),
            ])
            with self.assertRaisesRegex(ValueError, "non-monotonic samples"):
                summarize(root)

    def test_rejects_run_without_sample_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "no raw sample files"):
                summarize(Path(tmp))

    @staticmethod
    def row(repeat, case, elapsed, status, health, action="observe"):
        return {"case": case, "repeat": str(repeat), "elapsed_s": str(elapsed), "sample_s": "0.01",
                "health": health, "running": "True", "dependency": "healthy", "engine_restart_count": "0",
                "started_at": "start", "work_status": str(status), "action": action, "controller_attempts": "0"}

    def write_trial(self, root, repeat, case, samples=28, cleanup="passed"):
        trial = root / f"{repeat:02d}-{case}"
        trial.mkdir()
        rows = [self.row(repeat, case, i, 200, "healthy") for i in range(samples)]
        details = {"status": "passed", "cleanup": cleanup, "controller_attempts": 0,
                   "observed_restart": False, "end_work_healthy": True, "ever_unhealthy": False,
                   "initial": {"count": 0}, "final": {"count": 0}}
        if case == "unhealthy_alive":
            rows[-1].update(work_status="503", health="unhealthy")
            details.update(ever_unhealthy=True)
        elif case == "process_exit":
            rows[-1]["engine_restart_count"] = "1"
            details.update(observed_restart=True, initial={"count": 0}, final={"count": 1})
        elif case == "transient":
            rows[3].update(work_status="503", health="unhealthy", action="inject_recovery")
            details.update(ever_unhealthy=True)
        elif case == "guarded_recovery":
            rows[3].update(work_status="503", health="unhealthy", action="restart", controller_attempts="1")
            details.update(controller_attempts=1, observed_restart=True, ever_unhealthy=True)
        elif case == "persistent_dependency":
            rows[-1].update(work_status="503", health="unhealthy", dependency="unhealthy")
            details.update(ever_unhealthy=True)
        elif case == "recurring_failure":
            rows[3].update(work_status="503", health="unhealthy", action="restart", controller_attempts="1")
            rows[20].update(work_status="503", health="unhealthy", action="restart", controller_attempts="2")
            rows[21].update(work_status="503", health="unhealthy", action="cap", controller_attempts="2")
            details.update(controller_attempts=2, observed_restart=True, ever_unhealthy=True)
        if cleanup != "passed":
            details["status"] = "failed"
        with (trial / "samples.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=REQUIRED)
            writer.writeheader()
            writer.writerows(rows)
        details.update(case=case, repeat=repeat, sample_count=samples)
        (trial / "result.json").write_text(json.dumps(details))

    def test_validates_full_21_trial_coverage_and_cleanup(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for repeat in range(1, 4):
                for case in CASES:
                    self.write_trial(root, repeat, case,
                                     42 if case == "recurring_failure" else
                                     22 if case == "guarded_recovery" else 28)
            report = validate_matrix(root)
            self.assertEqual(report["observed_trials"], 21)

    def test_matrix_rejects_missing_trial(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for repeat in range(1, 4):
                for case in CASES:
                    if (repeat, case) != (3, "recurring_failure"):
                        self.write_trial(root, repeat, case,
                                         42 if case == "recurring_failure" else
                                         22 if case == "guarded_recovery" else 28)
            with self.assertRaisesRegex(ValueError, "matrix coverage mismatch"):
                validate_matrix(root)

    def test_matrix_rejects_insufficient_action_case_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for repeat in range(1, 4):
                for case in CASES:
                    samples = (21 if case == "guarded_recovery" else
                               41 if case == "recurring_failure" else 28)
                    self.write_trial(root, repeat, case, samples)
            with self.assertRaisesRegex(ValueError, "insufficient samples for 01-guarded_recovery: 21 < 22"):
                validate_matrix(root)

    def test_matrix_rejects_insufficient_recurring_failure_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for repeat in range(1, 4):
                for case in CASES:
                    samples = (22 if case == "guarded_recovery" else
                               41 if case == "recurring_failure" else 28)
                    self.write_trial(root, repeat, case, samples)
            with self.assertRaisesRegex(ValueError, "insufficient samples for 01-recurring_failure: 41 < 42"):
                validate_matrix(root)

    def test_matrix_rejects_failed_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for repeat in range(1, 4):
                for case in CASES:
                    self.write_trial(root, repeat, case,
                                     42 if case == "recurring_failure" else
                                     22 if case == "guarded_recovery" else 28,
                                     cleanup="failed" if (repeat, case) == (1, "healthy") else "passed")
            with self.assertRaisesRegex(ValueError, "did not pass or clean up"):
                validate_matrix(root)


if __name__ == "__main__":
    unittest.main()
