import unittest
from app.transactions import to_fen, Unit, Direction
from app.parsers import parse_tenpay_text, UnsupportedFormat

HEADER = "用户ID\t交易单号\t借贷类型\t交易时间\t交易金额(分)\t交易业务类型\t交易用途类型\t账户余额(分)"
ROW = "synthetic\t000123\t出\t2026/1/1 08:21\t22000\t测试\t测试\t0"


class TransactionTests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(to_fen("22000", Unit.FEN), 22000)
        self.assertEqual(to_fen("220.00", Unit.YUAN), 22000)
        self.assertEqual(to_fen("1.68", Unit.YUAN), 168)
        self.assertEqual(to_fen("0.10", Unit.YUAN) + to_fen("0.20", Unit.YUAN), 30)

    def test_invalid_amounts(self):
        for value, unit in [("1.5", Unit.FEN), ("1.001", Unit.YUAN),
                            ("-1", Unit.FEN), ("nan", Unit.YUAN),
                            ("1e3", Unit.YUAN), ("9223372036854775808", Unit.FEN),
                            ("1", "yuan")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                to_fen(value, unit)

    def test_header_mapping_and_source(self):
        result = parse_tenpay_text(HEADER + "\n" + ROW, "synthetic-1")
        self.assertTrue(result.ready)
        tx = result.transactions[0]
        self.assertEqual(tx.amount_fen, 22000)
        self.assertEqual(tx.direction, Direction.OUT)
        self.assertEqual(tx.transaction_id, "000123")
        self.assertEqual(tx.source_row, 2)
        self.assertEqual(tx.source_file_id, "synthetic-1")
        self.assertEqual(tx.raw_amount_unit, Unit.FEN)

    def test_reordered_columns(self):
        text = "\t".join(reversed(HEADER.split("\t"))) + "\n"
        text += "\t".join(reversed(ROW.split("\t")))
        self.assertEqual(parse_tenpay_text(text, "s").transactions[0].amount_fen, 22000)

    def test_unknown_unit_and_duplicate_header(self):
        for header in [HEADER.replace("交易金额(分)", "交易金额"),
                       HEADER + "\t交易金额(分)"]:
            with self.assertRaises(UnsupportedFormat):
                parse_tenpay_text(header + "\n" + ROW, "s")

    def test_bad_row_report(self):
        result = parse_tenpay_text(HEADER + "\n" + ROW + "\n" +
                                   ROW.replace("\t出\t", "\t未知\t"), "s")
        self.assertFalse(result.ready)
        self.assertEqual(result.input_rows, 2)
        self.assertEqual(len(result.transactions), 1)
        self.assertEqual(result.issues[0].source_row, 3)

    def test_empty_and_short_row(self):
        self.assertFalse(parse_tenpay_text(HEADER, "s").ready)
        result = parse_tenpay_text(HEADER + "\nshort", "s")
        self.assertFalse(result.ready)
        self.assertEqual(result.input_rows, 1)


if __name__ == "__main__":
    unittest.main()
