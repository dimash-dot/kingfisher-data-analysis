import argparse
import csv
import logging
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from parsing_code.csv_schema import CSV_FIELDS
from parsing_code.price_utils import parse_price

BASE_URL = "https://kingfisher.kz/"
DATA_DIR = Path(__file__).resolve().parents[1] / "data_raw"
SNAPSHOT_PATH = DATA_DIR / "products.csv"
DEFAULT_OUTPUT_PATH = DATA_DIR / "products_latest.csv"
USER_AGENT = "KingfisherDataAnalysis/1.0 (educational project)"


def fetch_soup(session: requests.Session, url: str) -> BeautifulSoup:
    response = session.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser")


def extract_subcategories(soup: BeautifulSoup) -> list[dict[str, str]]:
    subcategories = []
    for category_element in soup.find_all("li", class_="dropmenu"):
        category_title = category_element.find("span")
        submenu = category_element.find("ul", class_="submenu")
        if category_title is None or submenu is None:
            logging.warning("Skipping a category without a title or submenu")
            continue

        category_name = category_title.get_text(strip=True)
        for item in submenu.find_all("li"):
            link = item.find("a", href=True)
            if link is None:
                continue
            subcategory_name = link.get_text(strip=True)
            if not subcategory_name:
                continue
            subcategories.append(
                {
                    "category": category_name,
                    "name": subcategory_name,
                    "url": urljoin(BASE_URL, link["href"]),
                }
            )
    return subcategories


def extract_products(soup: BeautifulSoup) -> list[dict[str, str | None]]:
    products = []
    for product in soup.find_all("span", class_="wrapperPad"):
        title = product.find("a", class_="title")
        name = title.get_text(strip=True) if title else ""
        if not name:
            logging.warning("Skipping a product card without a name")
            continue

        description_element = product.find("span", class_="descript")
        price_element = product.find("span", class_="new")
        raw_price = price_element.get_text(strip=True) if price_element else None
        try:
            price = parse_price(raw_price)
        except ValueError as exc:
            logging.warning("Skipping invalid product price %r: %s", raw_price, exc)
            price = None

        products.append(
            {
                "product_name": name,
                "description": (
                    description_element.get_text(strip=True)
                    if description_element
                    else ""
                ),
                "price": str(price) if price is not None else "",
            }
        )
    return products


def scrape(
    max_subcategories: int,
    delay_seconds: float,
    output_path: Path,
    all_subcategories: bool = False,
) -> int:
    if delay_seconds < 1:
        raise ValueError("The delay between requests must be at least 1 second")
    output_path = output_path.resolve()
    if output_path == SNAPSHOT_PATH.resolve():
        raise ValueError("Refusing to overwrite the fixed data_raw/products.csv snapshot")
    if max_subcategories < 1 and not all_subcategories:
        raise ValueError("max_subcategories must be a positive number")

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    homepage = fetch_soup(session, BASE_URL)
    subcategories = extract_subcategories(homepage)
    selected = subcategories if all_subcategories else subcategories[:max_subcategories]
    rows = []

    for index, subcategory in enumerate(selected):
        time.sleep(delay_seconds)
        logging.info(
            "Fetching subcategory %d/%d: %s",
            index + 1,
            len(selected),
            subcategory["name"],
        )
        products = extract_products(fetch_soup(session, subcategory["url"]))
        for product in products:
            rows.append(
                {
                    "category": subcategory["category"],
                    "subcategory": subcategory["name"],
                    **product,
                }
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    logging.info("Wrote %d products to %s", len(rows), output_path)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect products from Kingfisher.kz")
    parser.add_argument(
        "--max-subcategories",
        type=int,
        default=2,
        help="maximum number of subcategories to visit (default: 2)",
    )
    parser.add_argument(
        "--all-subcategories",
        action="store_true",
        help="explicitly visit every available subcategory",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="pause between requests in seconds (minimum: 1)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="CSV output path; the fixed products.csv snapshot is never overwritten",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        scrape(
            max_subcategories=args.max_subcategories,
            delay_seconds=args.delay,
            output_path=args.output,
            all_subcategories=args.all_subcategories,
        )
    except (OSError, requests.RequestException, ValueError) as exc:
        parser.exit(status=1, message=f"Scraping failed: {exc}\n")


if __name__ == "__main__":
    main()
