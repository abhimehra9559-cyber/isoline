---
title: Calculate the Beneish M-score in Python
description: Calculate the eight-variable Beneish M-score in Python or from the command line to find companies whose accounts deserve a closer look for earnings manipulation.
---

# Calculate the Beneish M-score in Python

The Beneish M-score compares two years of accounts and looks for patterns that were common among
companies that had manipulated their earnings. A higher score, meaning less negative, is more
suspicious. Isoline calculates the eight-variable version.

```bash
pip install isoline
isoline scan AAPL --no-report
```

## In Python

```python
from isoline import scan

result = scan("AAPL")
if result.beneish_m is None:
    print("Not available:", result.notes)
else:
    print(f"M-score: {result.beneish_m:.2f}")
for flag in result.red_flags:
    print(flag.severity, flag.label, flag.value)
```

A score above -2.22 adds a high-severity entry to `red_flags`. Beneish's paper also discusses a
cutoff of -1.78, which flags fewer companies. To use it, compare the score yourself:

```python
from isoline import scan

score = scan("AAPL").beneish_m
print("flagged at -1.78:", score is not None and score > -1.78)
```

## The eight variables

| Variable | Rises when |
|---|---|
| DSRI | Receivables grow faster than sales |
| GMI | Gross margin falls |
| AQI | A larger share of assets is neither current nor property and equipment |
| SGI | Sales grow |
| DEPI | Depreciation slows |
| SGAI | Selling and administrative costs grow faster than sales |
| LVGI | Debt and current liabilities grow relative to assets |
| TATA | Net income exceeds operating cash flow |

The coefficients and definitions are in the [methodology](../methodology.md#beneish-m-score).
In the model, SGAI and LVGI have negative coefficients, so a rise in either lowers the score.

## Reading the result

A flag is a reason to read the filings, not proof of wrongdoing. Fast growth or an acquisition can
raise the score of an honest company. Isoline returns `None` for banks and insurers, and whenever
one of the eight variables lacks data for either year. It does not fill the gap with an average,
because a filled-in variable can move a company across the cutoff. This is not investment advice.

Source: Beneish, M. (1999), *The Detection of Earnings Manipulation*, Financial Analysts
Journal 55(5).

Next: [Piotroski F-score](piotroski-f-score-python.md) · [Altman Z-score](altman-z-score-python.md)
