"""Conservative tabular format adapter. No file writes or network access."""
import csv
import io
from dataclasses import dataclass
from datetime import datetime
from app.transactions import StandardTransaction, Direction, Unit, to_fen


TENPAY_FIELDS = frozenset({
    "用户ID", "交易单号", "借贷类型", "交易时间", "交易金额(分)",
    "交易业务类型", "交易用途类型", "账户余额(分)",
})


class UnsupportedFormat(ValueError):
    pass


@dataclass(frozen=True)
class RowIssue:
    source_row: int
    reason: str


@dataclass(frozen=True)
class ParseResult:
    transactions: tuple[StandardTransaction, ...]
    issues: tuple[RowIssue, ...]
    input_rows: int

    @property
    def ready(self) -> bool:
        return self.input_rows > 0 and not self.issues and len(self.transactions) == self.input_rows


def _time(value: str) -> str:
    for pattern in ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M",
                    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value.strip(), pattern).isoformat()
        except ValueError:
            pass
    raise ValueError("Unrecognized transaction time")


def parse_tenpay_text(text: str, source_file_id: str) -> ParseResult:
    """Recognize only the historical tab-separated header profile.
    
    The caller supplies decoded text and an opaque file reference.
    Unknown formats fail closed. No partial result may be committed.
    """
    if not source_file_id.strip():
        raise ValueError("Missing source file ID")
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff"), newline=""),
                        delimiter="\t", strict=True)
    try:
        header = next(reader, None)
    except csv.Error:
        raise UnsupportedFormat("Malformed tab-separated header") from None
    if header is None:
        raise UnsupportedFormat("Empty file")
    header = [column.strip() for column in header]
    if not TENPAY_FIELDS.issubset(header):
        raise UnsupportedFormat("Unrecognized header or amount unit")
    if any(header.count(field) != 1 for field in TENPAY_FIELDS):
        raise UnsupportedFormat("Ambiguous required columns")
    if any(field in header for field in ("交易金额(元)", "金额(元)", "交易金额", "金额")):
        raise UnsupportedFormat("Conflicting amount columns")
    positions = {key: header.index(key) for key in TENPAY_FIELDS}
    records, issues = [], []
    count = 0
    while True:
        row_number = reader.line_num + 1
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error:
            raise UnsupportedFormat("Malformed tab-separated document") from None
        if not row or not any(cell.strip() for cell in row):
            continue
        count += 1
        if len(row) != len(header):
            issues.append(RowIssue(row_number, "Column count mismatch"))
            continue
        try:
            def get(key):
                return row[positions[key]].strip()
            raw_direction = get("借贷类型")
            direction = {"入": Direction.IN, "出": Direction.OUT}.get(raw_direction)
            if direction is None:
                raise ValueError("Unknown direction")
            transaction_id = get("交易单号")
            if not transaction_id:
                raise ValueError("Missing transaction ID")
            raw_amount = get("交易金额(分)")
            records.append(StandardTransaction(
                source_format="tenpay_tsv_v1",
                source_file_id=source_file_id,
                source_row=row_number,
                transaction_time=_time(get("交易时间")),
                transaction_id=transaction_id,
                raw_amount=raw_amount,
                raw_amount_unit=Unit.FEN,
                direction=direction,
                raw_direction=raw_direction,
                amount_fen=to_fen(raw_amount, Unit.FEN),
            ))
        except ValueError as exc:
            issues.append(RowIssue(row_number, str(exc)))
    return ParseResult(tuple(records), tuple(issues), count)
