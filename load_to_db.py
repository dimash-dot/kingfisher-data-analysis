import argparse
import csv
import logging
from contextlib import closing
from decimal import Decimal
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

from db_config import get_database_config
from parsing_code.csv_schema import COLUMN_ALIASES
from parsing_code.price_utils import parse_price

DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "data_raw" / "products.csv"
INSERT_SQL = """
    INSERT INTO products (category, subcategory, product_name, description, price)
    VALUES %s
"""


def read_products(
    csv_path: Path,
) -> list[tuple[str, str, str, str | None, Decimal | None]]:
    products = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None:
            raise ValueError(f"{csv_path} does not contain a CSV header")

        columns = {}
        for column, aliases in COLUMN_ALIASES.items():
            matching_alias = next((name for name in aliases if name in reader.fieldnames), None)
            if matching_alias is None:
                raise ValueError(
                    f"{csv_path} is missing the column {column!r}; "
                    f"available columns: {reader.fieldnames}"
                )
            columns[column] = matching_alias

        for line_number, row in enumerate(reader, start=2):
            category = (row.get(columns["category"]) or "").strip()
            subcategory = (row.get(columns["subcategory"]) or "").strip()
            product_name = (row.get(columns["product_name"]) or "").strip()
            description = (row.get(columns["description"]) or "").strip() or None
            if not category or not subcategory or not product_name:
                raise ValueError(
                    f"{csv_path}:{line_number} has an empty category, "
                    "subcategory, or product_name"
                )
            try:
                price = parse_price(row.get(columns["price"]))
            except ValueError as exc:
                raise ValueError(f"{csv_path}:{line_number}: {exc}") from exc
            products.append((category, subcategory, product_name, description, price))

    if not products:
        raise ValueError(f"{csv_path} contains no product rows; refusing to clear the table")
    return products


def load_products(csv_path: Path) -> int:
    products = read_products(csv_path)
    with closing(psycopg2.connect(**get_database_config())) as connection:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("TRUNCATE TABLE products RESTART IDENTITY")
                execute_values(cursor, INSERT_SQL, products, page_size=500)
    return len(products)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the fixed CSV snapshot into PostgreSQL")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH, help="input CSV path")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        count = load_products(args.csv)
    except (OSError, UnicodeError, csv.Error, ValueError, psycopg2.Error) as exc:
        parser.exit(status=1, message=f"CSV load failed: {exc}\n")
    logging.info("Loaded %d products from %s", count, args.csv)


if __name__ == "__main__":
    main()
