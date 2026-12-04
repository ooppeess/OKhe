import sqlite3
import unittest
import test_import_store
from app.import_store import ImportRejected, MAX_BYTES


class IntegrityTests(unittest.TestCase):
    setUp = test_import_store.ImportTests.setUp

    def test_corrupted_original(self):
        file_id, _ = self.store.import_tsv(self.a, 'a.txt', self.raw)
        with self.store.connection() as db:
            db.execute('UPDATE source_files SET original_bytes=? WHERE id=?', (b'corrupt', file_id))
        with self.assertRaises(ImportRejected):
            self.store.original(self.a, file_id)

    def test_foreign_key(self):
        file_id, _ = self.store.import_tsv(self.a, 'a.txt', self.raw)
        with self.assertRaises(sqlite3.IntegrityError), self.store.connection() as db:
            db.execute('UPDATE transactions SET case_id=? WHERE source_file_id=?', (self.b, file_id))
        self.assertEqual(len(self.store.list_transactions(self.a)), 1)
        self.assertEqual(self.store.list_transactions(self.b), [])

    def test_invalid_encoding(self):
        with self.assertRaises(ImportRejected):
            self.store.import_tsv(self.a, 'a.txt', b'\xff')

    def test_size_limit(self):
        for raw in (b'', b'x' * (MAX_BYTES + 1)):
            with self.assertRaises(ImportRejected):
                self.store.import_tsv(self.a, 'a.txt', raw)

    def test_missing_case(self):
        with self.assertRaises(KeyError):
            self.store.import_tsv('missing', 'a.txt', self.raw)

    def test_empty_header_message(self):
        from test_transactions import HEADER
        with self.assertRaisesRegex(ImportRejected, 'No transaction rows'):
            self.store.import_tsv(self.a, 'a.txt', HEADER.encode())
