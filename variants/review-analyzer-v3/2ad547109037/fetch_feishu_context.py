"""Fetch and persist Listing, Alexa, and own-product demographic Feishu tables."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.data_fetchers.feishu_fetcher import FeishuFetcher


BASE_ID = "P9L2bZrXbayewqs1QbEc0LaAnhh"
TABLES = {
    "listing": "tblmMBLhbhQ5ExL2",
    "alexa": "tblSlh97FgzK4wCc",
    "product_demographics": "tblJd1eSI1Ev8h33",
}


def fetch_table(output_dir: Path, table_name: str) -> pd.DataFrame:
    fetcher = FeishuFetcher({
        "base_id": BASE_ID,
        "table_id": TABLES[table_name],
        "output_dir": str(output_dir),
    })
    if not fetcher.validate_config():
        raise RuntimeError(f"飞书配置不可用：{table_name}")
    csv_path = fetcher.fetch(output_name=table_name)
    return pd.read_csv(csv_path, encoding="utf-8-sig")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--review-csv", required=True)
    parser.add_argument("--our-asins", required=True)
    parser.add_argument("--reuse-exports", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    review_frame = pd.read_csv(args.review_csv, encoding="utf-8-sig", low_memory=False)
    review_asins = set(review_frame["ASIN"].dropna().astype(str).str.strip())
    our_asins = {value.strip().upper() for value in args.our_asins.split(",") if value.strip()}
    relevant_asins = review_asins | our_asins

    listing = (
        pd.read_csv(output_dir / "feishu_export_listing.csv", encoding="utf-8-sig")
        if args.reuse_exports else fetch_table(output_dir, "listing")
    )
    listing = listing[listing["asin"].isin(relevant_asins)]
    listing.to_csv(output_dir / "feishu_listing_records.csv", index=False, encoding="utf-8-sig")

    alexa = (
        pd.read_csv(output_dir / "feishu_export_alexa.csv", encoding="utf-8-sig")
        if args.reuse_exports else fetch_table(output_dir, "alexa")
    )
    alexa = alexa[alexa["asin"].isin(relevant_asins)]
    alexa.to_csv(output_dir / "feishu_alexa_records.csv", index=False, encoding="utf-8-sig")

    demographics = (
        pd.read_csv(output_dir / "feishu_export_product_demographics.csv", encoding="utf-8-sig")
        if args.reuse_exports else fetch_table(output_dir, "product_demographics")
    )
    demographics = demographics[demographics["asin"].isin(our_asins)]
    demographics.to_csv(
        output_dir / "feishu_product_demographics.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print(f"Listing records: {len(listing)}")
    print(f"Alexa records: {len(alexa)}")
    print(f"Product demographic rows: {len(demographics)}")


if __name__ == "__main__":
    main()
