import tempfile
import unittest
from pathlib import Path

from farm_watering.actions import Action, load_actions, replay, save_actions


class FakeSink:
    def __init__(self):
        self.actions = []
        self.released = False

    def perform(self, action):
        self.actions.append(action)

    def release_all(self):
        self.released = True


class ActionTests(unittest.TestCase):
    def test_json_round_trip(self):
        actions = [Action(0.2, "key_down", key="w"), Action(1.2, "click", x=.5, y=.4, button="left")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "route.json"
            save_actions(path, actions)
            self.assertEqual(load_actions(path), actions)

    def test_replay_timing_and_release(self):
        actions = [Action(0.5, "key_down", key="w"), Action(1.0, "key_up", key="w")]
        sink, delays = FakeSink(), []
        self.assertTrue(replay(actions, sink, lambda: False, delays.append))
        self.assertEqual(delays, [0.5, 0.5])
        self.assertTrue(sink.released)

    def test_stop_releases_keys(self):
        sink = FakeSink()
        self.assertFalse(replay([Action(1, "key_down", key="w")], sink, lambda: True, lambda _: None))
        self.assertTrue(sink.released)


if __name__ == "__main__":
    unittest.main()
