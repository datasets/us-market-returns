<a className="gh-badge" href="https://datahub.io/core/us-market-returns"><img src="https://badgen.net/badge/icon/View%20on%20datahub.io/orange?icon=https://datahub.io/datahub-cube-badge-icon.svg&label&scale=1.25" alt="badge" /></a>

US shares have returned about 10% a year since 1926, yet only six of the 99 years to 2025 came in between 8% and 12%. Total return of the US stock market, every month since July 1926, with dividends included. Also the one-month Treasury bill rate, the growth of $1 invested in 1926, an annual table, and the Fama/French size and value factors. Updated monthly from the Kenneth R. French Data Library.

**$1 invested in the US stock market in July 1926 grew to about $19,400 by October 2026, about 10.3% a year** (dividends reinvested, before inflation, taxes and costs). The same $1 in one-month Treasury bills grew to about $26, or 3.3% a year. Figures are from the October 2026 release and change as new months are added.

## Data

### `data/us-market-returns-monthly.csv`

One row per month from 1926-07. Returns and rates are in **percent for that month** (1.5 means 1.5%).

| Column | Meaning |
|---|---|
| `month` | YYYY-MM |
| `market_return` | Total return of the US stock market, dividends included. Equals `market_excess_return` + `risk_free_rate` |
| `market_excess_return` | Market return minus the T-bill rate: the monthly equity premium (Fama/French `Mkt-RF`) |
| `risk_free_rate` | One-month Treasury bill return (Fama/French `RF`) |
| `smb` | Size factor, small minus big (Fama/French `SMB`) |
| `hml` | Value factor, high minus low book-to-market (Fama/French `HML`) |
| `growth_of_1` | Value at the end of the month of $1 invested at the start of July 1926, dividends reinvested. In dollars, not percent |

Example: in July 1926 the market returned 3.11%. The T-bill return that month was 0.22%, so the excess return was 2.89%.

### `data/us-market-returns-annual.csv`

One row per calendar year from 1927, as published by the source (monthly returns compounded January to December). Same columns, keyed by `year`, in percent for the year. The worst years were 1931 (-43.8%), 2008 (-36.7%) and 1937 (-34.7%); the best were 1933 (+56.8%), 1954 (+50.3%) and 1935 (+45.0%).

### What "the market" is

The market return is the value-weighted return of all CRSP firms incorporated in the US and listed on the NYSE, AMEX or NASDAQ that have a CRSP share code of 10 or 11 (ordinary common shares), as defined by the source. It covers the listed market as a whole, but not on the same footing throughout: CRSP's file for 1926 to 1962 was [built from New York Stock Exchange shares](https://en.wikipedia.org/wiki/Center_for_Research_in_Security_Prices), and NASDAQ only opened in 1971, so the early decades leave out shares traded elsewhere. It is not an index provider's index, and not returns for individual stocks. Stock-level returns come from CRSP, which is licensed (most universities have it through WRDS).

The one-month T-bill rate is from Ibbotson Associates until May 2024 and from the ICE BofA US 1-Month Treasury Bill Index from June 2024.

### Notes

- The source recomputes history when CRSP updates its database, so older months can change slightly between releases. `crsp_vintage` in `datapackage.json` records the CRSP release used.
- Returns are nominal (not adjusted for inflation).
- To compound returns yourself, convert from percent first: growth = product of (1 + market_return / 100).

## Use it

Python (pandas):

```python
import pandas as pd

url = "https://datahub.io/core/us-market-returns/_r/-/data/us-market-returns-monthly.csv"
df = pd.read_csv(url, parse_dates=["month"], index_col="month")

# Annualised return between two dates
r = df.loc["1926-07":"2000-12", "market_return"] / 100
print((1 + r).prod() ** (12 / len(r)) - 1)
```

Excel or Google Sheets: download the CSV and open it. With monthly returns in column B, starting in row 2, the annualised return is

```
=PRODUCT(1+B2:B2000/100)^(12/COUNT(B2:B2000))-1
```

(in older Excel, confirm with Ctrl+Shift+Enter).

## Preparation

`scripts/process.py` downloads the source zip, reads the monthly and annual tables, adds `market_return` and `growth_of_1`, and writes the CSVs. It stops with an error, without writing anything, if the source layout changes, a value is missing or malformed, a month is missing, fewer rows come back than already published, or the latest month is more than 5 months old. A GitHub Action runs it monthly.

```
make
make validate
```

## Source and licence

Kenneth R. French Data Library, Tuck School of Business, Dartmouth: [Fama/French 3 Factors][ff] ([description][desc]). The series are computed by Eugene F. Fama and Kenneth R. French from CRSP data (Center for Research in Security Prices, University of Chicago Booth School of Business).

The library publishes the data openly; its only notice is "Copyright Eugene F. Fama and Kenneth R. French". We found no terms of use. Please cite the library when you use this data.

Related: [S&P 500 monthly price, dividends and earnings since 1871](https://datahub.io/core/s-and-p-500).

[ff]: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
[desc]: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_factors.html
