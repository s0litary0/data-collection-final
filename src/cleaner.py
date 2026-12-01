from typing import Any
from pathlib import Path
import re

import pandas as pd

from src.conf import get_logger


logger = get_logger(__name__)

MONTHS_RU = {
    "янв": "01",
    "фев": "02",
    "мар": "03",
    "апр": "04",
    "май": "05",
    "мая": "05",
    "июн": "06",
    "июл": "07",
    "авг": "08",
    "ав": "08",
    "сен": "09",
    "сент": "09",
    "окт": "10",
    "ноя": "11",
    "дек": "12",
}


def parse_price(value: Any) -> float:
    """Parse price to float representation"""

    if value is None or pd.isna(value):
        return float("nan")

    value_str = str(value).strip()

    if not value_str:
        return float("nan")

    if "бесплатно" in value_str.lower():
        return 0.0

    value_str = re.sub(r"[^\d,\.]", "", value_str)
    value_str = value_str.replace(",", ".")

    return float(value_str)


def parse_reviews(tooltip):
    """Extract (summary, pct, count) from review tooltip."""

    if tooltip is None or pd.isna(tooltip) or not tooltip:
        return None, None, None

    summary = tooltip.split("<br>")[0].strip()

    m = re.search(r"(\d+)%\s+из\s+([\d,\s]+)", tooltip, re.IGNORECASE)

    if not m:
        return summary, None, None

    pct = int(m.group(1))
    count = int(re.sub(r"[,\s]", "", m.group(2)))

    return summary, pct, count


def parse_release_date(value: str | None) -> Any:
    """Parse date from russian str repr to datetime"""

    if pd.isna(value) or not value:
        return None

    value = str(value).lower().strip()

    value = re.sub(r"г\.?", "", value)
    value = re.sub(r"\.", "", value).strip()

    for month, number in MONTHS_RU.items():
        if month in value:
            value = value.replace(month, number)
            break

    print(value)
    print(pd.to_datetime(value, errors="coerce", format=r"%d %m %Y"))

    return pd.to_datetime(value, errors="coerce", format=r"%d %m %Y")


def clean(raw_path: Path) -> pd.DataFrame:

    logger.info(f"Reading file: {raw_path}")

    df = pd.read_json(raw_path)
    logger.info(f"Raw rows: {len(df)}")

    # app_id type
    df["app_id"] = pd.to_numeric(df["app_id"], errors="coerce")
    df = df.dropna(subset=["app_id", "title"])
    df["app_id"] = df["app_id"].astype("int64")

    # duplicates
    before = len(df)
    df = df.drop_duplicates(subset="app_id")
    logger.info(f"Removed {before - len(df)} duplicates")

    # text normalization
    df["title"] = df["title"].str.replace(r"\s+", " ", regex=True).str.strip()

    # prices format
    df["original_price"] = df["original_price"].map(parse_price)
    df["final_price"] = df["final_price"].map(parse_price)

    df["original_price"] = df["original_price"].fillna(df["final_price"])

    # discount_pct format
    df["discount_pct"] = (
        df["discount_pct"]
        .fillna("0")
        .str.extract(r"(\d+)")[0]
        .fillna(0)
        .astype("int64")
    )

    # release date
    df["release_date"] = df["release_date"].apply(parse_release_date)
    df["release_date"] = pd.to_datetime(df["release_date"].dt.strftime("%Y-%m-%d"), errors="coerce")

    # reviews
    parsed = df["review_tooltip"].map(parse_reviews)
    df["review_summary"] = parsed.map(lambda t: t[0]).astype("category")
    df["review_pct"] = parsed.map(lambda t: t[1]).astype("Int64")
    df["review_count"] = parsed.map(lambda t: t[2]).astype("Int64")

    cols = [
        "app_id",
        "title",
        "release_date",
        "original_price",
        "final_price",
        "discount_pct",
        "review_summary",
        "review_pct",
        "review_count",
        "image_url",
        "url",
    ]
    df = df[cols].reset_index(drop=True)

    logger.info(
        f"Clean rows: {len(df)}, "
        f"(missing release_date: {df['release_date'].isna().sum()}, "
        f"missing reviews: {df['review_pct'].isna().sum()})"
    )

    return df.copy()

