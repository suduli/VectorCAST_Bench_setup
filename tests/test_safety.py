import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import test_bench_setup as tbs  # noqa: E402


def make_zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data, symlink in entries:
            info = zipfile.ZipInfo(name)
            if symlink:
                info.external_attr = (0o120777 << 16)
            z.writestr(info, data)
    buf.seek(0)
    return zipfile.ZipFile(buf)


class ProjectNameTest(unittest.TestCase):
    def test_plain_name_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(tbs.validate_project_name(d, "Proj1"),
                             str(Path(d).resolve() / "Proj1"))

    def test_escaping_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ["..", "../x", "/etc", "a/b", "a\\b", "C:x", "."]:
                with self.subTest(name=name):
                    with self.assertRaises(ValueError):
                        tbs.validate_project_name(d, name)


class ZipCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.dest = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_normal_archive_passes(self):
        tbs.check_zip_members(make_zip([("src/a.c", "x", False), ("src/", "", False)]), self.dest)

    def test_bad_members_are_rejected(self):
        for entries in ([("../evil.c", "x", False)], [("/abs.c", "x", False)],
                        [("C:/win.c", "x", False)], [("link", "/etc/passwd", True)]):
            with self.subTest(entries=entries[0][0]):
                with self.assertRaises(ValueError):
                    tbs.check_zip_members(make_zip(entries), self.dest)

    def test_existing_file_is_not_overwritten(self):
        Path(self.dest, "a.c").write_text("mine")
        with self.assertRaises(ValueError):
            tbs.check_zip_members(make_zip([("a.c", "x", False)]), self.dest)

    def test_size_limit(self):
        old = tbs.MAX_EXTRACTED_BYTES
        tbs.MAX_EXTRACTED_BYTES = 3
        try:
            with self.assertRaises(ValueError):
                tbs.check_zip_members(make_zip([("big.c", "12345", False)]), self.dest)
        finally:
            tbs.MAX_EXTRACTED_BYTES = old


if __name__ == "__main__":
    unittest.main()
