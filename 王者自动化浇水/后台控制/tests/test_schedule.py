import unittest
from datetime import datetime, timedelta

from farm_watering.schedule import SCHEDULES, WateringTask


class ScheduleTests(unittest.TestCase):
    def test_known_schedules(self):
        self.assertEqual(SCHEDULES[1], (0, 20, 40, 44))
        self.assertEqual(SCHEDULES[32][-1], 1408)

    def test_due_and_expired_nodes(self):
        start = datetime(2026, 7, 6, 10, 0)
        task = WateringTask(1, start, completed=[0])
        self.assertEqual(task.due_nodes(start + timedelta(minutes=20)), [1])
        self.assertEqual(task.expired_nodes(start + timedelta(minutes=31)), [1])

    def test_round_trip(self):
        task = WateringTask(8, datetime(2026, 7, 6, 10, 0), [0, 1], True, "日常.json")
        self.assertEqual(WateringTask.from_dict(task.to_dict()), task)

    def test_old_task_without_route_is_compatible(self):
        task = WateringTask.from_dict({"crop_hours": 1, "started_at": "2026-07-07T10:00:00"})
        self.assertIsNone(task.route_file)


if __name__ == "__main__":
    unittest.main()
