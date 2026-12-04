"""Standard CNY transaction model; no floating-point money."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from enum import Enum
import re


class Unit(str, Enum):
    YUAN = "yuan"
    FEN = "fen"


class Direction(str, Enum):
    IN = "IN"
    OUT = "OUT"
    OTHER = "OTHER"


def to_fen(raw: str, unit: Unit) -> int:
    """Convert an explicit unit to nonnegative integer fen, without rounding."""
    if not isinstance(raw, str) or not isinstance(unit, Unit):
        raise ValueError("Explicit text amount and unit required")
    value = raw.strip()
    if not re.fullmatch(r"[0-9]{1,19}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Invalid amount")
    try:
        with localcontext() as ctx:
            ctx.prec = 32
            number = Decimal(value)
            fen = number * 100 if unit is Unit.YUAN else number
    except InvalidOperation as exc:
        raise ValueError("Invalid amount") from exc
    if fen != fen.to_integral_value() or fen > 2**63 - 1:
        raise ValueError("Amount is not an exact SQLite integer")
    return int(fen)


@dataclass(frozen=True)
class StandardTransaction:
    source_format: str
    source_file_id: str
    source_row: int
    transaction_time: str
    transaction_id: str
    raw_amount: str
    raw_amount_unit: Unit
    direction: Direction
    raw_direction: str
    amount_fen: int
    currency: str = "CNY"

    def __post_init__(self):
        if not self.source_file_id or self.source_row < 2:
            raise ValueError("Missing source reference")
        if self.currency != "CNY" or type(self.amount_fen) is not int:
            raise ValueError("Only exact CNY integer amounts supported")
        if self.amount_fen != to_fen(self.raw_amount, self.raw_amount_unit):
            raise ValueError("Amount does not match source")
        if not isinstance(self.direction, Direction):
            raise ValueError("Invalid direction")
