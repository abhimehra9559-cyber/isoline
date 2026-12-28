# Roadmap

## Release blockers

1. Run the SEC provider once against the live service with a real contact address. See
   [data sources](data-sources.md#live-checks). Mixed reporting currencies, share classes and
   quotes in pence were checked on live Yahoo data. Those cases and short fiscal years have tests.
2. Run the [release checklist](release-process.md) and verify the public deployments.

## After the data checks

- Verify two additional model input sets before assigning scores. Ohlson (1980) needs the
  correctly rebased GNP price-level index and funds from operations. Operating cash flow is not
  an automatic substitute. Mohanram (2005) needs comparable industry-year medians, quarterly
  variability and separately disclosed advertising and R&D. A hand-picked list of two companies
  cannot stand in for the industry. Neither score is emitted in this preview.
- Confirm the Financial Modeling Prep adapter with a real key. The provider guide calls it
  experimental until then.
- Name each missing input in the notes for unavailable ratios, and consider flagging auditor
  changes from filing disclosures.
- Add independently licensed index membership with effective dates. Today the CLI accepts
  user-maintained lists and named example groups.
- Extend keyboard-first TUI views to peers, saved watchlists and screening.
- Add sector-specific models only when providers supply bank capital, net interest and REIT adjustments.
- Evaluate dividend and earnings-power models before introducing Monte Carlo distributions.
- Consider portfolio weighting and a local-only HTTP API once the SDK contracts stabilize.
