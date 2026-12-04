"""Development-only atomic import of synthetic historical TSV bills."""
from hashlib import sha256
from uuid import uuid4
from app.database import CaseStore
from app.parsers import parse_tenpay_text

MAX_BYTES = 10 * 1024 * 1024


class ImportRejected(ValueError):
    pass


class BillStore(CaseStore):
    def __init__(self, path):
        super().__init__(path)
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS source_files (
                    case_id TEXT NOT NULL REFERENCES cases(id),
                    id TEXT NOT NULL,
                    original_name TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    original_bytes BLOB NOT NULL,
                    PRIMARY KEY(case_id,id),
                    UNIQUE(case_id,sha256)
                );
                CREATE TABLE IF NOT EXISTS transactions (
                    case_id TEXT NOT NULL,
                    source_file_id TEXT NOT NULL,
                    source_row INTEGER NOT NULL CHECK(source_row >= 2),
                    source_format TEXT NOT NULL,
                    transaction_time TEXT NOT NULL,
                    transaction_id TEXT NOT NULL,
                    raw_amount TEXT NOT NULL,
                    raw_amount_unit TEXT NOT NULL CHECK(raw_amount_unit IN ('fen','yuan')),
                    direction TEXT NOT NULL CHECK(direction IN ('IN','OUT','OTHER')),
                    raw_direction TEXT NOT NULL,
                    amount_fen INTEGER NOT NULL CHECK(typeof(amount_fen)='integer' AND amount_fen >= 0),
                    currency TEXT NOT NULL CHECK(currency='CNY'),
                    PRIMARY KEY(case_id,source_file_id,source_row),
                    FOREIGN KEY(case_id,source_file_id) REFERENCES source_files(case_id,id)
                );
            """)

    @staticmethod
    def _require_case(db, case_id, writable=False):
        row = db.execute("SELECT archived FROM cases WHERE id=?", (case_id,)).fetchone()
        if row is None:
            raise KeyError("Unknown case")
        if writable and row["archived"]:
            raise ImportRejected("Archived case")

    def import_tsv(self, case_id, original_name, raw, encoding="utf-8-sig"):
        if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
            raise ImportRejected("Invalid file size")
        if (not isinstance(original_name, str) or not 1 <= len(original_name) <= 255
                or any(c in original_name for c in "/\\:")
                or any(ord(c) < 32 for c in original_name)
                or original_name in (".", "..")):
            raise ImportRejected("Invalid file name")
        if encoding not in ("utf-8-sig", "gb18030"):
            raise ImportRejected("Unsupported encoding")
        file_id = uuid4().hex
        digest = sha256(raw).hexdigest()
        try:
            decoded = raw.decode(encoding, errors="strict")
        except UnicodeError:
            raise ImportRejected("Invalid encoding") from None
        result = parse_tenpay_text(decoded, file_id)
        if result.input_rows == 0:
            raise ImportRejected("No transaction rows")
        if not result.ready:
            raise ImportRejected("Invalid rows: " + ", ".join(
                str(issue.source_row) for issue in result.issues[:20]))
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._require_case(db, case_id, writable=True)
            if db.execute("SELECT 1 FROM source_files WHERE case_id=? AND sha256=?",
                          (case_id, digest)).fetchone():
                raise ImportRejected("Duplicate file in case")
            db.execute("INSERT INTO source_files VALUES(?,?,?,?,?)",
                       (case_id, file_id, original_name, digest, raw))
            db.executemany("INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", [
                (case_id, t.source_file_id, t.source_row, t.source_format,
                 t.transaction_time, t.transaction_id, t.raw_amount,
                 t.raw_amount_unit.value, t.direction.value, t.raw_direction,
                 t.amount_fen, t.currency) for t in result.transactions
            ])
        return file_id, result.input_rows

    def list_transactions(self, case_id):
        with self.connection() as db:
            self._require_case(db, case_id)
            return [dict(row) for row in db.execute(
                "SELECT * FROM transactions WHERE case_id=? ORDER BY source_file_id,source_row",
                (case_id,))]

    def original(self, case_id, file_id):
        with self.connection() as db:
            self._require_case(db, case_id)
            row = db.execute("SELECT original_bytes,sha256 FROM source_files WHERE case_id=? AND id=?",
                             (case_id, file_id)).fetchone()
            if row is None:
                raise KeyError("Unknown source file")
            raw = row["original_bytes"]
            if sha256(raw).hexdigest() != row["sha256"]:
                raise ImportRejected("Original checksum mismatch")
            return raw
