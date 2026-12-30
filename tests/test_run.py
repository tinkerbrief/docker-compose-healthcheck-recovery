import json
from pathlib import Path
import signal
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from lab import run


class FakeClock:
    def __init__(self):
        self.value = 0

    def monotonic(self):
        self.value += 1
        return float(self.value)


class FakeLab:
    def __init__(self, interruptions=None, signal_during_cleanup=False, cleanup_error=None):
        self.interruptions = interruptions
        self.signal_during_cleanup = signal_during_cleanup
        self.cleanup_error = cleanup_error
        self.probe_count = 0

    def compose(self, *args, **kwargs):
        return subprocess.CompletedProcess(args, 0, stdout="compose logs", stderr="")

    def inspect(self, service):
        return {"health": "healthy", "running": True, "count": 0,
                "started_at": "stable-start", "image_id": "sha256:test"}

    def probe(self, service, action):
        self.probe_count += 1
        if self.interruptions and self.probe_count == 1 and not self.signal_during_cleanup:
            self.interruptions.handle(signal.SIGINT, None)
        return 200

    def cleanup(self):
        if self.signal_during_cleanup:
            self.interruptions.handle(signal.SIGTERM, None)
        return subprocess.CompletedProcess([], 0, stdout="", stderr="")

    def remaining_resources(self):
        if self.cleanup_error:
            raise RuntimeError(self.cleanup_error)
        return "", ""


class RunCleanupAndSignalTests(unittest.TestCase):
    def test_container_query_error_is_not_treated_as_empty_resources(self):
        lab = run.Lab("tb025-cleanup-test", Path("."))
        failed = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with patch.object(lab, "compose", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "docker compose ps cleanup verification failed"):
                lab.remaining_resources()

    def test_network_query_error_is_not_treated_as_empty_resources(self):
        lab = run.Lab("tb025-cleanup-test", Path("."))
        ok = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        failed = subprocess.CompletedProcess([], 1, stdout="", stderr="daemon unavailable")
        with patch.object(lab, "compose", return_value=ok), patch.object(run, "cmd", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "docker network ls cleanup verification failed"):
                lab.remaining_resources()

    def run_healthy_case(self, root, interruptions, fake_lab):
        clock = FakeClock()
        with patch.object(run, "Lab", return_value=fake_lab), \
                patch.object(run.time, "monotonic", side_effect=clock.monotonic), \
                patch.object(run.time, "sleep", return_value=None):
            return run.run_case("healthy", 1, root, interruptions)

    def test_cleanup_inspection_failure_fails_trial_and_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_lab = FakeLab(cleanup_error="docker network ls cleanup verification failed (1)")
            result = self.run_healthy_case(Path(tmp), run.InterruptController(), fake_lab)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["cleanup"], "failed")
            saved = json.loads((Path(tmp) / "01-healthy" / "result.json").read_text())
            self.assertEqual(saved["status"], "failed")
            self.assertIn("cleanup verification failed", saved["cleanup_error"])

    def test_sigint_during_trial_preserves_evidence_and_fails_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            interruptions = run.InterruptController()
            fake_lab = FakeLab(interruptions=interruptions)
            result = self.run_healthy_case(Path(tmp), interruptions, fake_lab)
            trial = Path(tmp) / "01-healthy"
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["interruption"], {"signal": "SIGINT", "phase": "trial"})
            self.assertTrue((trial / "samples.csv").exists())
            self.assertTrue((trial / "compose.log").exists())
            self.assertEqual(json.loads((trial / "result.json").read_text())["status"], "failed")

    def test_sigterm_during_finalization_is_deferred_and_fails_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            interruptions = run.InterruptController()
            fake_lab = FakeLab(interruptions=interruptions, signal_during_cleanup=True)
            result = self.run_healthy_case(Path(tmp), interruptions, fake_lab)
            trial = Path(tmp) / "01-healthy"
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["cleanup"], "passed")
            self.assertEqual(result["interruption"], {"signal": "SIGTERM", "phase": "finalization"})
            self.assertEqual(json.loads((trial / "result.json").read_text())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
