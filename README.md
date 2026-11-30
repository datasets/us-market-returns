<a className="gh-badge" href="https://datahub.io/core/us-market-returns"><img src="https://badgen.net/badge/icon/View%20on%20datahub.io/orange?icon=https://datahub.io/datahub-cube-badge-icon.svg&label&scale=1.25" alt="badge" /></a>

Monthly total return of the US stock market from July 1926 to the latest month, with the one-month Treasury bill rate and the Fama/French size and value factors.

## Data

One file, `data/us-market-returns-monthly.csv`, one row per month. Values are percent for that month.

| Column | Meaning |
|---|---|
| `month` | YYYY-MM |
| `market_return` | Total return of the US stock market: all NYSE, AMEX and NASDAQ stocks in CRSP, value-weighted, dividends included. `market_excess_return` + `risk_free_rate` |
| `market_excess_return` | Market return minus the risk-free rate (Fama/French `Mkt-RF`) |
| `risk_free_rate` | One-month Treasury bill return (Fama/French `RF`) |
| `smb` | Size factor, small minus big (Fama/French `SMB`) |
| `hml` | Value factor, high minus low book-to-market (Fama/French `HML`) |

Example: in July 1926 the market returned 3.11%, of which 0.22% was the T-bill rate.

### Notes

- This is a whole-market series, not an index provider's index, and not returns for individual stocks. Stock-level returns come from CRSP, which is licensed (most universities have it through WRDS).
- The source recomputes history when CRSP updates its database, so older months can change slightly between releases. `crsp_vintage` in `datapackage.json` records the CRSP release used.
- To compound returns, convert from percent first: growth = product of (1 + market_return / 100).

## Preparation

`scripts/process.py` downloads the source zip, keeps the monthly table (the file also holds an annual table), adds `market_return`, checks that months run from 1926-07 with no gaps, and writes the CSV. A GitHub Action runs it monthly.

```
make
```

## Source and licence

Kenneth R. French Data Library, Tuck School of Business, Dartmouth: [Fama/French 3 Factors][ff]. The series are computed by Eugene F. Fama and Kenneth R. French from CRSP data (CRSP, Center for Research in Security Prices, University of Chicago Booth School of Business). The 1-month T-bill rate is from Ibbotson Associates until May 2024 and from the ICE BofA US 1-Month Treasury Bill Index after.

The library publishes the data openly; its only notice is "Copyright Eugene F. Fama and Kenneth R. French". We found no terms of use. Please cite the library when you use this data.

[ff]: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
