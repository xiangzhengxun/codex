import tempfile
import unittest
from pathlib import Path

from farm_watering.routes import RouteLibrary, normalize_name


class RouteLibraryTests(unittest.TestCase):
    def test_normalize_name(self):
        self.assertEqual(normalize_name(" 日常/浇水 "), "日常_浇水")
        with self.assertRaises(ValueError):
            normalize_name("...")

    def test_create_list_rename_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "recording.tmp"
            source.write_text("[]", encoding="utf-8")
            library = RouteLibrary(root / "routes")
            library.create_from(source, "路线一")
            self.assertEqual(library.names(), ["路线一"])
            library.rename("路线一", "路线二")
            self.assertEqual(library.names(), ["路线二"])
            library.delete("路线二")
            self.assertEqual(library.names(), [])

    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); library = RouteLibrary(root / "routes")
            library.path("已有").write_text("[]", encoding="utf-8")
            source = root / "new.tmp"; source.write_text("[]", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                library.create_from(source, "已有")


if __name__ == "__main__":
    unittest.main()
