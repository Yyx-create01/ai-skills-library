#!/usr/bin/env python3
"""
Normalize CSV column names to match what the analysis scripts expect.
Run before asin_filter.py / ai_filter.py.
"""
import csv
import os
import glob
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Mapping: actual CSV column name -> expected column name
COLUMN_MAP = {
    '点击量': '点击',
    '订单': '广告订单',
    '总订单': '广告订单',
    '总广告订单': '广告订单',
    '总销售额': '广告销售额',
    '广告销售额': '广告销售额',
}

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def normalize_csv(input_path, output_path=None):
    """Read a CSV, rename columns, write back."""
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = base + '_normalized' + ext

    with open(input_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        original_headers = reader.fieldnames

        # Build new headers
        new_headers = []
        rename_log = []
        for h in original_headers:
            new_h = COLUMN_MAP.get(h.strip(), h)
            new_headers.append(new_h)
            if new_h != h:
                rename_log.append(f'  {h} -> {new_h}')

        rows = list(reader)

    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=new_headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Normalized: {os.path.basename(input_path)}")
    print(f"  Rows: {len(rows)}, Columns: {len(new_headers)}")
    if rename_log:
        print("  Renames:")
        for r in rename_log:
            print(r)
    print(f"  Output: {os.path.basename(output_path)}")
    return output_path


def main():
    csv_files = sorted(glob.glob(os.path.join(DATA_DIR, '*.csv')))
    # Skip already normalized files
    csv_files = [f for f in csv_files if '_normalized' not in f]

    if not csv_files:
        print("No CSV files found in data/")
        return

    print(f"Found {len(csv_files)} CSV file(s)\n")

    results = []
    for f in csv_files:
        out = normalize_csv(f)
        results.append(out)

    print(f"\nDone. {len(results)} file(s) normalized.")


if __name__ == '__main__':
    main()
