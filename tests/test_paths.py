import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from app.paths import application_root, resource_root, database_path


class PathTests(unittest.TestCase):
    def test_source(self):
        with patch.object(sys, "frozen", False, create=True):
            self.assertEqual(application_root(), resource_root())
            self.assertEqual(database_path(), resource_root() / "data" / "okhe.sqlite3")

    def test_frozen(self):
        exe = Path.cwd() / "synthetic-portable" / "OKhe.exe"
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)):
            self.assertEqual(application_root(), exe.parent.resolve())
            self.assertEqual(database_path(), exe.parent.resolve() / "data" / "okhe.sqlite3")
