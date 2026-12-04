import unittest
from decimal import Decimal

from parsing_code.price_utils import parse_price


class ParsePriceTests(unittest.TestCase):
    def test_removes_currency_and_thousands_spacing(self) -> None:
        self.assertEqual(parse_price("7 500 Т"), Decimal("7500"))

    def test_normalizes_decimal_and_thousands_separators(self) -> None:
        self.assertEqual(parse_price("1.234,50"), Decimal("1234.50"))

    def test_unavailable_price_becomes_missing(self) -> None:
        self.assertIsNone(parse_price("Цена не указана"))
        self.assertIsNone(parse_price(""))

    def test_negative_price_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_price("-4")


if __name__ == "__main__":
    unittest.main()
