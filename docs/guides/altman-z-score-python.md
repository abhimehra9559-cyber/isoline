---
title: Calculate the Altman Z-score in Python
description: Calculate the Altman Z″-score for a listed company in Python or from the command line, with the formula, a worked example and the safe, grey and distress zones.
---

# Calculate the Altman Z-score in Python

The Altman Z-score combines balance-sheet ratios into one number that indicates the risk of
financial distress. Isoline calculates the Z″ version, which uses book equity and leaves out sales,
so it also suits companies that are not manufacturers.

```bash
pip install isoline
isoline check AAPL
```

## In Python

```python
from isoline import scan

result = scan("AAPL")
z = result.health.altman_z
if z is None:
    print("Not available:", result.notes)
elif z > 2.6:
    print(f"{z:.2f} safe zone")
elif z >= 1.1:
    print(f"{z:.2f} grey zone")
else:
    print(f"{z:.2f} distress zone")
```

## The formula

`Z″ = 6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4`

This example uses a **made-up company**, with amounts in millions.

| Term | Definition | Example | Weighted |
|---|---|---|---:|
| X1 | Working capital / total assets | (720 − 380) / 1,900 | 1.174 |
| X2 | Retained earnings / total assets | 520 / 1,900 | 0.892 |
| X3 | EBIT / total assets | 250 / 1,900 | 0.884 |
| X4 | Book equity / total liabilities | 920 / 980 | 0.986 |
| **Z″** | | | **3.94** |

A Z″ of 3.94 is in the safe zone, which starts above 2.6. The grey zone runs from 1.1 to 2.6 and
the distress zone is below 1.1.

## Common mistakes

- **Mixing versions.** The original 1968 Z-score uses market value and sales, and its zones are
  2.99 and 1.81. Compare a Z″ only with the Z″ zones.
- **Adding 3.25.** One form of the model for emerging markets adds this constant. Isoline does not,
  and its zones match the form without it.
- **Scoring banks.** The model does not apply to banks and insurers, so Isoline returns `None` and
  a note for them.

The score describes past statements and is not investment advice. Sources and other details are in
the [methodology](../methodology.md#altman-z-score).

Next: [Beneish M-score](beneish-m-score-python.md) · [Piotroski F-score](piotroski-f-score-python.md)
