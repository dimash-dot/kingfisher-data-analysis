import csv
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from load_to_db import read_products


class ReadProductsTests(unittest.TestCase):
    def read_rows(self, headers: list[str], row: list[str]) -> list[tuple]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "products.csv"
            with path.open("w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(headers)
                writer.writerow(row)
            return read_products(path)

    def test_reads_fixed_russian_snapshot_and_missing_description(self) -> None:
        rows = self.read_rows(
            ["Категория", "Подкатегория", "Продукт", "Описание", "Цена"],
            ["Рыба", "Филе", "Филе рыбы", "", "7 500 Т"],
        )
        self.assertEqual(
            rows,
            [("Рыба", "Филе", "Филе рыбы", None, Decimal("7500"))],
        )

    def test_reads_scraper_schema(self) -> None:
        rows = self.read_rows(
            ["category", "subcategory", "product_name", "description", "price"],
            ["Fish", "Fillet", "Fish fillet", "Fresh", "1,200"],
        )
        self.assertEqual(rows[0][0:4], ("Fish", "Fillet", "Fish fillet", "Fresh"))
        self.assertEqual(rows[0][4], Decimal("1200"))

    def test_refuses_empty_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "products.csv"
            path.write_text(
                "category,subcategory,product_name,description,price\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "refusing to clear"):
                read_products(path)


if __name__ == "__main__":
    unittest.main()
