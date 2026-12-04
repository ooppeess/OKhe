import tempfile
import unittest
from pathlib import Path
from app.database import CaseStore


class CaseStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.sqlite3"
        self.store = CaseStore(self.path)

    def test_persistence(self):
        key = self.store.create("合成测试案件")
        self.assertEqual(CaseStore(self.path).get(key)["name"], "合成测试案件")

    def test_independent_cases(self):
        a = self.store.create("测试A")
        b = self.store.create("测试B")
        self.assertNotEqual(a, b)
        self.store.archive(a)
        self.assertEqual(self.store.get(b)["archived"], 0)
        self.assertEqual([x["id"] for x in self.store.list()], [b])
        self.assertEqual(len(self.store.list(True)), 2)

    def test_invalid_and_unknown(self):
        for name in ("", " ", "a"*101, "a\x00b"):
            with self.assertRaises(ValueError):
                self.store.create(name)
        with self.assertRaises(KeyError):
            self.store.get("missing")
        with self.assertRaises(KeyError):
            self.store.archive("missing")

    def test_sql_parameters(self):
        name = "test'); DROP TABLE cases;--"
        key = self.store.create(name)
        self.assertEqual(self.store.get(key)["name"], name)
