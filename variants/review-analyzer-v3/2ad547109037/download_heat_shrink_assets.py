import csv
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
RAW_JSON = ROOT / "data" / "feishu_listing_raw.json"
DEFAULT_CSV = Path(r"C:\Users\Administrator\Desktop\yyx工作文件\产品listing信息抓取_Listing信息抓取_竞品.csv")
DEFAULT_OUTPUT = ROOT / "output" / "heat-shrink-competitor-selling-points-20260724" / "assets"
AUTH_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"


def get_token() -> str:
    config_path = Path.home() / ".feishu_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    payload = json.dumps({"app_id": config["app_id"], "app_secret": config["app_secret"]}).encode()
    response = json.loads(
        urlopen(Request(AUTH_URL, data=payload, headers={"Content-Type": "application/json"}), timeout=30).read()
    )
    token = response.get("tenant_access_token")
    if not token:
        raise RuntimeError(f"Unable to obtain Feishu token: {response}")
    return token


def target_asins(csv_path: Path) -> set[str]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {
            row["ASIN"].strip().upper()
            for row in csv.DictReader(handle)
            if row.get("listing标签", "").strip() == "热缩接线端子"
        }


def safe_name(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value)


def main() -> None:
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT
    output_dir.mkdir(parents=True, exist_ok=True)

    asins = target_asins(csv_path)
    records = json.loads(RAW_JSON.read_text(encoding="utf-8"))
    selected = [record for record in records if str(record.get("fields", {}).get("ASIN", "")).upper() in asins]
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}
    manifest = []

    for record in selected:
        fields = record["fields"]
        asin = str(fields["ASIN"]).upper()
        asin_dir = output_dir / asin
        asin_dir.mkdir(exist_ok=True)
        entry = {"asin": asin, "secondary": [], "aplus": []}
        for field_name, key in (("副图预览", "secondary"), ("A+图片预览", "aplus")):
            for index, item in enumerate(fields.get(field_name) or [], start=1):
                original_name = item.get("name") or f"{key}_{index}.jpg"
                extension = Path(original_name).suffix or ".jpg"
                filename = f"{key}_{index:02d}{extension.lower()}"
                destination = asin_dir / safe_name(filename)
                url = item.get("url")
                status = "exists"
                if not destination.exists() and url:
                    try:
                        data = urlopen(Request(url, headers=headers), timeout=60).read()
                        destination.write_bytes(data)
                        status = "downloaded"
                    except Exception as exc:
                        status = f"error: {exc}"
                entry[key].append({
                    "path": str(destination),
                    "original_name": original_name,
                    "file_token": item.get("file_token", ""),
                    "status": status,
                    "size": destination.stat().st_size if destination.exists() else 0,
                })
        manifest.append(entry)
        print(f"{asin}: secondary={len(entry['secondary'])}, aplus={len(entry['aplus'])}")

    manifest_path = output_dir.parent / "asset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved manifest: {manifest_path}")


if __name__ == "__main__":
    main()
