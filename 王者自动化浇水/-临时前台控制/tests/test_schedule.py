import unittest
from datetime import datetime, timedelta

from farm_watering.schedule import SCHEDULES, WateringTask


class ScheduleTests(unittest.TestCase):
    def test_known_schedules(self):
        self.assertEqual(SCHEDULES[5], (0, 100, 200, 220))
        self.assertEqual(SCHEDULES[20], (0, 400, 800, 880))
        self.assertEqual(SCHEDULES[60], (0, 1200, 2400, 2640))
        self.assertEqual(SCHEDULES[1920][-1], 84480)

    def test_due_and_expired_nodes(self):
        start = datetime(2026, 7, 6, 10, 0)
        task = WateringTask(60, start, completed=[0])
        self.assertEqual(task.due_nodes(start + timedelta(minutes=20)), [1])
        self.assertEqual(task.expired_nodes(start + timedelta(minutes=31)), [1])

    def test_five_minute_schedule_is_second_accurate(self):
        start = datetime(2026, 7, 7, 10, 0)
        task = WateringTask(5, start, completed=[0])
        self.assertEqual(task.due_at(1), start + timedelta(minutes=1, seconds=40))
        self.assertEqual(task.due_at(3), start + timedelta(minutes=3, seconds=40))

    def test_loop_deduplicates_cycle_boundary(self):
        task = WateringTask(480, datetime(2026, 7, 7, 0, 0), loop_hours=12)
        offsets = task.event_offsets()
        self.assertEqual(offsets[:7], (0, 9600, 19200, 21120, 30720, 40320, 42240))
        self.assertEqual(offsets.count(21120), 1)

    def test_loop_is_limited_to_requested_hours(self):
        task = WateringTask(5, datetime(2026, 7, 7, 0, 0), loop_hours=24)
        self.assertLessEqual(task.event_offsets()[-1], 24 * 3600)
        self.assertGreater(len(task.event_offsets()), 1000)

    def test_round_trip(self):
        task = WateringTask(480, datetime(2026, 7, 6, 10, 0), [0, 1], True, "日常.json")
        self.assertEqual(WateringTask.from_dict(task.to_dict()), task)

    def test_old_task_without_route_is_compatible(self):
        task = WateringTask.from_dict({"crop_hours": 1, "started_at": "2026-07-07T10:00:00"})
        self.assertEqual(task.crop_minutes, 60)
        self.assertIsNone(task.route_file)


if __name__ == "__main__":
    unittest.main()
