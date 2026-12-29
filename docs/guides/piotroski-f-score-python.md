---
title: Calculate the Piotroski F-score in Python
description: Calculate the nine-signal Piotroski F-score for a listed company in Python or from the command line, see which signals pass, and screen several tickers.
---

# Calculate the Piotroski F-score in Python

The Piotroski F-score rates a company from 0 to 9. It gives one point for each of nine yes-or-no
tests on profitability, funding and efficiency, taken from three years of balance sheets.
This page gets the score with Isoline, shows which tests passed, and screens a list of companies.

```bash
pip install isoline
```

## From the command line

```bash
isoline check AAPL
isoline scan AAPL --no-report
```

`check` prints the F-score and the Altman Z″-score. `scan` adds ratios, growth and red flags.
Neither needs an API key.

## In Python

```python
from isoline import scan

result = scan("AAPL")
print("F-score:", result.health.piotroski_f)
for signal, passed in result.health.piotroski_signals.items():
    print("pass" if passed else "fail", signal)
for note in result.notes:
    print("note:", note)
```

`piotroski_f` is `None` when any of the nine tests lacks data, and a note names the missing ones.
Isoline does not count a missing test as a fail, because that would make the company look weaker
than its filings show.

## The nine signals

| Group | A point when |
|---|---|
| Profitability | Return on assets is positive |
| Profitability | Operating cash flow is positive |
| Profitability | Return on assets rose from last year |
| Profitability | Operating cash flow is above net income |
| Funding | Long-term debt fell relative to average assets |
| Funding | The current ratio rose |
| Funding | The number of shares did not rise |
| Efficiency | Gross margin rose |
| Efficiency | Asset turnover rose |

The exact formulas are in the [methodology](../methodology.md#piotroski-f-score-0-9).

## Screen several companies

```python
from isoline import scan
from isoline.sdk import IsolineError

rows = []
for ticker in ["AAPL", "MSFT", "INFY.NS"]:
    try:
        result = scan(ticker)
    except IsolineError as exc:
        print("skipped", ticker, exc)
        continue
    if result.health.piotroski_f is not None:
        rows.append((result.health.piotroski_f, ticker))

for score, ticker in sorted(rows, reverse=True):
    print(score, ticker)
```

Use Yahoo Finance symbols, with the exchange suffix outside the US (`INFY.NS`, `VOD.L`).

## Reading the result

Scores of 8 or 9 are usually read as strong and scores below 5 as weak. Piotroski designed the
test for companies with a low price relative to book value, so it says less about fast-growing
companies. Several signals also have no useful meaning for banks. The score describes past
statements. It is not investment advice.

Source: Piotroski, J. (2000), *Value Investing: The Use of Historical Financial Statement
Information to Separate Winners from Losers*, Journal of Accounting Research 38.

Next: [Altman Z-score](altman-z-score-python.md) · [Beneish M-score](beneish-m-score-python.md)
