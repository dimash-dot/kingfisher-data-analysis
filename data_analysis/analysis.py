import argparse
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from parsing_code.csv_schema import COLUMN_ALIASES
from parsing_code.price_utils import parse_price

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = ROOT_DIR / "data_raw" / "products.csv"
DEFAULT_IMAGE_DIR = ROOT_DIR / "images"


def load_snapshot(csv_path: Path) -> pd.DataFrame:
    frame = pd.read_csv(csv_path, encoding="utf-8-sig")
    rename_columns = {}
    for column, aliases in COLUMN_ALIASES.items():
        matching_alias = next((name for name in aliases if name in frame.columns), None)
        if matching_alias is None:
            raise ValueError(f"{csv_path} is missing the column {column!r}")
        rename_columns[matching_alias] = column
    frame = frame.rename(columns=rename_columns)
    if frame.empty:
        raise ValueError(f"{csv_path} contains no product rows")

    numeric_prices = []
    for row_number, value in enumerate(frame["price"], start=2):
        if pd.isna(value):
            numeric_prices.append(math.nan)
            continue
        try:
            price = parse_price(str(value))
        except ValueError as exc:
            raise ValueError(f"{csv_path}:{row_number}: {exc}") from exc
        numeric_prices.append(float(price) if price is not None else math.nan)

    frame["price"] = numeric_prices
    frame["description"] = frame["description"].fillna("").astype(str).str.strip()
    return frame


def analyze(csv_path: Path = DEFAULT_CSV_PATH, image_dir: Path = DEFAULT_IMAGE_DIR) -> None:
    frame = load_snapshot(csv_path)
    priced = frame["price"].dropna()
    if priced.empty:
        raise ValueError("No numeric prices are available for analysis")

    first_quartile = priced.quantile(0.25)
    third_quartile = priced.quantile(0.75)
    interquartile_range = third_quartile - first_quartile
    lower_fence = first_quartile - 1.5 * interquartile_range
    upper_fence = third_quartile + 1.5 * interquartile_range
    inliers = priced[priced.between(lower_fence, upper_fence)]
    outlier_count = int((~priced.between(lower_fence, upper_fence)).sum())

    missing_descriptions = int(frame["description"].eq("").sum())
    category_counts = frame.groupby("category", dropna=False).size()
    duplicate_products = int(
        frame.duplicated(subset=["category", "subcategory", "product_name"]).sum()
    )

    print(f"Rows: {len(frame)}")
    print(f"Categories: {frame['category'].nunique()}")
    print(f"Subcategories: {frame['subcategory'].nunique()}")
    print(f"Missing prices: {int(frame['price'].isna().sum())}")
    print(f"Missing descriptions: {missing_descriptions}")
    print(f"Duplicate category/subcategory/product keys: {duplicate_products}")
    print(f"Price median (all priced rows): {priced.median():.2f} KZT")
    print(f"Price range (all priced rows): {priced.min():.2f} - {priced.max():.2f} KZT")
    print(
        "IQR outliers excluded from the histogram: "
        f"{outlier_count} of {len(priced)} "
        f"(fences: {lower_fence:.2f} - {upper_fence:.2f} KZT)"
    )
    print(f"Category with most rows: {category_counts.max()} rows")

    image_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(10, 6))
    plt.hist(inliers, bins=30, edgecolor="black")
    plt.title("Price distribution (IQR outliers excluded)")
    plt.xlabel("Price (KZT)")
    plt.ylabel("Product count")
    plt.tight_layout()
    plt.savefig(image_dir / "price_distribution.png", dpi=160)
    plt.close()

    category_medians = (
        frame.dropna(subset=["price"])
        .groupby("category")["price"]
        .median()
        .sort_values(ascending=False)
    )
    plt.figure(figsize=(12, 7))
    category_medians.plot(kind="bar", color="steelblue")
    plt.title("Median product price by category")
    plt.xlabel("Category")
    plt.ylabel("Median price (KZT)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(image_dir / "median_price_by_category.png", dpi=160)
    plt.close()
    print(f"Charts saved to {image_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze the fixed product CSV snapshot")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH, help="input CSV path")
    parser.add_argument(
        "--images",
        type=Path,
        default=DEFAULT_IMAGE_DIR,
        help="directory for generated charts",
    )
    args = parser.parse_args()
    analyze(args.csv, args.images)


if __name__ == "__main__":
    main()
