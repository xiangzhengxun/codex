import threading
import unittest

from farm_watering.recorder import guarded_wait


class FocusGuardTests(unittest.TestCase):
    def test_guard_runs_repeatedly_during_wait(self):
        calls = []
        guarded_wait(.12, threading.Event(), lambda: calls.append(1))
        self.assertGreaterEqual(len(calls), 3)

    def test_guard_returns_quickly_when_stopped(self):
        stopped = threading.Event(); stopped.set()
        calls = []
        guarded_wait(10, stopped, lambda: calls.append(1))
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
