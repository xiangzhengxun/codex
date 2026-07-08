import json
import tempfile
import unittest
from pathlib import Path

from farm_watering.app import atomic_json


class AppStorageTests(unittest.TestCase):
    def test_atomic_json_creates_parent_and_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "state.json"
            atomic_json(path, {"ok": True, "中文": "浇水"})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["中文"], "浇水")


if __name__ == "__main__":
    unittest.main()
