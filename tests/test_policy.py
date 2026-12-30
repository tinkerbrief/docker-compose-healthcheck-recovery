import unittest
from lab.policy import Policy

class PolicyTests(unittest.TestCase):
    def test_three_consecutive_failures(self):
        p = Policy()
        self.assertEqual([p.observe(t, "unhealthy", "healthy") for t in range(3)],
                         ["observe", "observe", "restart"])
    def test_transient_resets_counter(self):
        p = Policy()
        p.observe(0, "unhealthy", "healthy")
        p.observe(1, "unhealthy", "healthy")
        p.observe(2, "healthy", "healthy")
        self.assertEqual(p.observe(3, "unhealthy", "healthy"), "observe")
    def test_dependency_outage_suppressed(self):
        p = Policy()
        self.assertTrue(all(p.observe(t, "unhealthy", "unhealthy") == "skip_dependency" for t in range(30)))
        self.assertEqual(p.attempts, 0)
    def test_cooldown_and_cap(self):
        p = Policy(threshold=1, cooldown=10, cap=2)
        self.assertEqual(p.observe(0, "unhealthy", "healthy"), "restart")
        self.assertEqual(p.observe(1, "unhealthy", "healthy"), "cooldown")
        self.assertEqual(p.observe(10, "unhealthy", "healthy"), "restart")
        self.assertEqual(p.observe(100, "unhealthy", "healthy"), "cap")
    def test_stopped_not_restarted(self):
        p = Policy(threshold=1)
        self.assertEqual(p.observe(0, "unhealthy", "healthy", False), "observe")
        self.assertEqual(p.attempts, 0)
    def test_bad_config(self):
        with self.assertRaises(ValueError):
            Policy(cap=0)
