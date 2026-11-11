import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data_fetchers.feishu_fetcher import FeishuFetcher


OUTPUT = Path(__file__).resolve().parent / "feishu_alexa_raw.json"


def main():
    fetcher = FeishuFetcher({
        "base_id": "P9L2bZrXbayewqs1QbEc0LaAnhh",
        "table_id": "tblSlh97FgzK4wCc",
        "output_dir": str(OUTPUT.parent),
    })
    if not fetcher.validate_config():
        raise RuntimeError("Feishu Alexa configuration is unavailable")
    records = fetcher._fetch_all_records()
    rows = fetcher._flatten_records(records)
    OUTPUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "output": str(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
