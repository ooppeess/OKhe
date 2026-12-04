import tempfile
import unittest
from pathlib import Path
from app.import_store import BillStore, ImportRejected
from test_transactions import HEADER, ROW


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic.sqlite3"
        self.store = BillStore(self.path)
        self.a = self.store.create("Synthetic A")
        self.b = self.store.create("Synthetic B")
        self.raw = (HEADER + "\n" + ROW).encode("utf-8")

    def test_round_trip(self):
        file_id, count = self.store.import_tsv(self.a, "synthetic.txt", self.raw)
        self.assertEqual(count, 1)
        reopened = BillStore(self.path)
        self.assertEqual(reopened.original(self.a, file_id), self.raw)
        self.assertEqual(reopened.list_transactions(self.a)[0]["amount_fen"], 22000)

    def test_isolation_and_duplicate(self):
        file_id, _ = self.store.import_tsv(self.a, "a.txt", self.raw)
        self.assertEqual(self.store.list_transactions(self.b), [])
        with self.assertRaises(KeyError):
            self.store.original(self.b, file_id)
        with self.assertRaises(ImportRejected):
            self.store.import_tsv(self.a, "renamed.txt", self.raw)
        self.store.import_tsv(self.b, "b.txt", self.raw)
        self.assertEqual(len(self.store.list_transactions(self.a)), 1)
        self.assertEqual(len(self.store.list_transactions(self.b)), 1)

    def test_bad_rows_no_partial_import(self):
        with self.assertRaises(ImportRejected):
            self.store.import_tsv(self.a, "bad.txt", self.raw + b"\nshort")
        self.assertEqual(self.store.list_transactions(self.a), [])
        with self.store.connection() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM source_files").fetchone()[0], 0)

    def test_archived_and_filename(self):
        with self.assertRaises(ImportRejected):
            self.store.import_tsv(self.a, "../bad.txt", self.raw)
        self.store.archive(self.a)
        with self.assertRaises(ImportRejected):
            self.store.import_tsv(self.a, "a.txt", self.raw)

    def test_explicit_encoding(self):
        raw = (HEADER + "\n" + ROW).encode("gb18030")
        file_id, _ = self.store.import_tsv(self.a, "a.txt", raw, encoding="gb18030")
        self.assertEqual(self.store.original(self.a, file_id), raw)

    def test_database_rollback(self):
        with self.store.connection() as db:
            db.execute("CREATE TRIGGER test_fail BEFORE INSERT ON transactions "
                       "BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.import_tsv(self.a, "a.txt", self.raw)
        with self.store.connection() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM source_files").fetchone()[0], 0)
