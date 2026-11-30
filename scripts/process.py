"""Build US stock market returns from the Kenneth French Data Library.

Source: F-F_Research_Data_Factors_CSV.zip (Fama/French 3 factors). The CSV in
the zip holds two tables: monthly rows keyed YYYYMM, then annual rows keyed
YYYY (January to December, compounded from the monthly returns).

Output:
- data/us-market-returns-monthly.csv, with a growth_of_1 column (value of $1
  invested at the start of July 1926, dividends reinvested)
- data/us-market-returns-annual.csv
- row counts, date range and CRSP vintage in datapackage.json

The script stops with an error, and writes nothing, if the source layout
changes, a value is missing or malformed, history shrinks, or the latest month
is out of date.
"""

import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

SOURCE = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    "F-F_Research_Data_Factors_CSV.zip"
)
ROOT = Path(__file__).resolve().parent.parent
MONTHLY = ROOT / "data" / "us-market-returns-monthly.csv"
ANNUAL = ROOT / "data" / "us-market-returns-annual.csv"
DATAPACKAGE = ROOT / "datapackage.json"
EXPECTED_HEADER = ["", "Mkt-RF", "SMB", "HML", "RF"]
SENTINELS = {Decimal("-99.99"), Decimal("-999")}
# French usually publishes a month's data 1 to 3 months later.
MAX_LAG_MONTHS = 5

MONTHLY_FIELDS = [
    "month",
    "market_return",
    "market_excess_return",
    "risk_free_rate",
    "smb",
    "hml",
    "growth_of_1",
]
ANNUAL_FIELDS = ["year", "market_return", "market_excess_return", "risk_free_rate", "smb", "hml"]


def fail(msg: str):
    sys.exit(f"ERROR: {msg}")


def fetch() -> str:
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0 (compatible; datahub.io core datasets)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            fail(f"expected one CSV in the zip, found {names}")
        return zf.read(names[0]).decode("latin-1")


def to_decimal(value: str, line: str) -> Decimal:
    try:
        d = Decimal(value)
    except InvalidOperation:
        fail(f"non-numeric value {value!r} in {line!r}")
    if d in SENTINELS:
        fail(f"missing-value marker {value} in {line!r}")
    return d


def places(d: Decimal) -> int:
    return max(0, -d.as_tuple().exponent)


def read_table(lines, start, key_pattern):
    """Rows after the header at `start`, up to the first blank line.

    Every non-blank line in between must be a well-formed data row."""
    if [c.strip() for c in lines[start].split(",")] != EXPECTED_HEADER:
        fail(f"unexpected table header {lines[start]!r}")
    rows = []
    for line in lines[start + 1 :]:
        if not line.strip():
            break
        cells = [c.strip() for c in line.split(",")]
        if len(cells) != 5 or not re.fullmatch(key_pattern, cells[0]):
            fail(f"malformed row {line!r}")
        key, mkt_rf, smb, hml, rf = cells
        values = [to_decimal(v, line) for v in (mkt_rf, smb, hml, rf)]
        rows.append((key, *values))
    if not rows:
        fail("empty table")
    return rows


def market(mkt_rf: Decimal, rf: Decimal) -> Decimal:
    # Same precision as the inputs: Mkt-RF + RF is exact.
    return (mkt_rf + rf).quantize(Decimal(1).scaleb(-max(places(mkt_rf), places(rf))))


def parse(text: str):
    lines = text.splitlines()
    vintage = None
    for line in lines[:10]:
        m = re.search(r"(\d{6}) CRSP database", line)
        if m:
            vintage = f"{m.group(1)[:4]}-{m.group(1)[4:]}"
    if vintage is None:
        fail("CRSP vintage line not found in the file header")

    monthly_idx = next((i for i, l in enumerate(lines) if [c.strip() for c in l.split(",")] == EXPECTED_HEADER), None)
    if monthly_idx is None:
        fail("monthly table header not found; the source layout has changed")
    annual_title = next((i for i, l in enumerate(lines) if "Annual Factors" in l), None)
    if annual_title is None or annual_title < monthly_idx:
        fail("annual table not found after the monthly table")

    monthly = []
    growth = Decimal(1)
    for key, mkt_rf, smb, hml, rf in read_table(lines, monthly_idx, r"\d{6}"):
        mkt = market(mkt_rf, rf)
        growth *= 1 + mkt / 100
        monthly.append([f"{key[:4]}-{key[4:]}", mkt, mkt_rf, rf, smb, hml, round(growth, 4)])

    annual = [
        [key, market(mkt_rf, rf), mkt_rf, rf, smb, hml]
        for key, mkt_rf, smb, hml, rf in read_table(lines, annual_title + 1, r"\d{4}")
    ]
    return monthly, annual, vintage


def month_index(ym: str) -> int:
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def check(monthly, annual):
    if monthly[0][0] != "1926-07":
        fail(f"first month should be 1926-07, got {monthly[0][0]}")
    for prev, row in zip(monthly, monthly[1:]):
        if month_index(row[0]) != month_index(prev[0]) + 1:
            fail(f"gap or duplicate before {row[0]}")
    if annual[0][0] != "1927":
        fail(f"first year should be 1927, got {annual[0][0]}")
    for prev, row in zip(annual, annual[1:]):
        if int(row[0]) != int(prev[0]) + 1:
            fail(f"gap or duplicate before {row[0]}")

    today = date.today()
    lag = today.year * 12 + today.month - 1 - month_index(monthly[-1][0])
    if lag > MAX_LAG_MONTHS:
        fail(f"latest month {monthly[-1][0]} is {lag} months old")

    for path, rows in ((MONTHLY, monthly), (ANNUAL, annual)):
        if path.exists():
            with path.open() as f:
                old = sum(1 for _ in f) - 1
            if len(rows) < old:
                fail(f"{path.name}: {len(rows)} rows, fewer than the {old} already published")


def write(path: Path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields)
        w.writerows(rows)


def main():
    monthly, annual, vintage = parse(fetch())
    check(monthly, annual)
    write(MONTHLY, MONTHLY_FIELDS, monthly)
    write(ANNUAL, ANNUAL_FIELDS, annual)

    dp = json.loads(DATAPACKAGE.read_text())
    counts = {"us-market-returns-monthly": len(monthly), "us-market-returns-annual": len(annual)}
    for res in dp["resources"]:
        res["count_of_rows"] = counts[res["name"]]
    dp["temporal"] = {"start": monthly[0][0], "end": monthly[-1][0]}
    dp["crsp_vintage"] = vintage
    DATAPACKAGE.write_text(json.dumps(dp, indent=2, ensure_ascii=False) + "\n")

    years = len(monthly) / 12
    final = monthly[-1][-1]
    cagr = (float(final) ** (1 / years) - 1) * 100
    print(
        f"{len(monthly)} months, {monthly[0][0]} to {monthly[-1][0]}; {len(annual)} years, "
        f"{annual[0][0]} to {annual[-1][0]}; CRSP vintage {vintage}; "
        f"$1 grew to ${final:,.2f} ({cagr:.2f}% a year)"
    )


if __name__ == "__main__":
    main()
