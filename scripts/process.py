"""Build monthly US stock market returns from the Kenneth French Data Library.

Source: F-F_Research_Data_Factors_CSV.zip (Fama/French 3 factors, monthly).
The CSV in the zip holds two tables: monthly rows keyed YYYYMM, then annual
rows keyed YYYY. Only the monthly table is used.

Output: data/us-market-returns-monthly.csv and the row count, date range and
CRSP vintage in datapackage.json.
"""

import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

SOURCE = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    "F-F_Research_Data_Factors_CSV.zip"
)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "us-market-returns-monthly.csv"
DATAPACKAGE = ROOT / "datapackage.json"
EXPECTED_HEADER = ["", "Mkt-RF", "SMB", "HML", "RF"]


def fetch() -> str:
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0 (compatible; datahub.io core datasets)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            sys.exit(f"Expected one CSV in the zip, found {names}")
        return zf.read(names[0]).decode("latin-1")


def parse(text: str):
    lines = text.splitlines()
    vintage = None
    for line in lines[:10]:
        m = re.search(r"(\d{6}) CRSP database", line)
        if m:
            vintage = f"{m.group(1)[:4]}-{m.group(1)[4:]}"

    header_idx = next(
        (i for i, l in enumerate(lines) if [c.strip() for c in l.split(",")] == EXPECTED_HEADER),
        None,
    )
    if header_idx is None:
        sys.exit("Monthly table header not found; the source layout has changed")

    rows = []
    for line in lines[header_idx + 1 :]:
        cells = [c.strip() for c in line.split(",")]
        if not re.fullmatch(r"\d{6}", cells[0]):
            break  # end of the monthly table
        if len(cells) != 5:
            sys.exit(f"Unexpected row: {line!r}")
        key, mkt_rf, smb, hml, rf = cells
        month = f"{key[:4]}-{key[4:]}"
        market = round(float(mkt_rf) + float(rf), 2)
        rows.append([month, f"{market:.2f}", mkt_rf, rf, smb, hml])
    return rows, vintage


def check(rows):
    if not rows or rows[0][0] != "1926-07":
        sys.exit(f"First month should be 1926-07, got {rows[0][0] if rows else None}")
    prev_y, prev_m = 1926, 6
    for r in rows:
        y, m = int(r[0][:4]), int(r[0][5:])
        exp_y, exp_m = (prev_y + 1, 1) if prev_m == 12 else (prev_y, prev_m + 1)
        if (y, m) != (exp_y, exp_m):
            sys.exit(f"Gap or duplicate before {r[0]}")
        prev_y, prev_m = y, m


def main():
    rows, vintage = parse(fetch())
    check(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([
            "month",
            "market_return",
            "market_excess_return",
            "risk_free_rate",
            "smb",
            "hml",
        ])
        w.writerows(rows)

    dp = json.loads(DATAPACKAGE.read_text())
    res = dp["resources"][0]
    res["count_of_rows"] = len(rows)
    dp["temporal"] = {"start": rows[0][0], "end": rows[-1][0]}
    if vintage:
        dp["crsp_vintage"] = vintage
    DATAPACKAGE.write_text(json.dumps(dp, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(rows)} months, {rows[0][0]} to {rows[-1][0]}, CRSP vintage {vintage}")


if __name__ == "__main__":
    main()
