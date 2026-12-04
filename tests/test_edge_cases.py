import unittest
from decimal import localcontext
from app.transactions import to_fen, Unit
from app.parsers import parse_tenpay_text, UnsupportedFormat, ParseResult
from test_transactions import HEADER, ROW


class EdgeTests(unittest.TestCase):
    def test_decimal_context_independence(self):
        with localcontext() as ctx:
            ctx.prec = 3
            self.assertEqual(to_fen('1234.56', Unit.YUAN), 123456)

    def test_malformed_header(self):
        with self.assertRaises(UnsupportedFormat):
            parse_tenpay_text('"unterminated', 's')

    def test_ready_requires_complete_count(self):
        self.assertFalse(ParseResult((), (), 1).ready)

    def test_conflicting_amount_columns(self):
        with self.assertRaises(UnsupportedFormat):
            parse_tenpay_text(HEADER+'\t交易金额(元)\n'+ROW+'\t220', 's')

    def test_sqlite_limit(self):
        self.assertEqual(to_fen('92233720368547758.07', Unit.YUAN), 2**63-1)
        with self.assertRaises(ValueError):
            to_fen('92233720368547758.08', Unit.YUAN)

    def test_bom_and_blank_lines(self):
        result = parse_tenpay_text('\ufeff'+HEADER+'\r\n\r\n'+ROW, 's')
        self.assertTrue(result.ready)
        self.assertEqual(result.transactions[0].source_row, 3)
