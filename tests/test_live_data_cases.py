"""Shapes seen in live provider responses, reduced to small synthetic companies."""

from __future__ import annotations

import csv
import urllib.error
import urllib.request
from unittest.mock import Mock, patch

import pandas as pd
import pytest
from typer.testing import CliRunner

from examples.make_sample_assets import synthetic
from isoline.cli.app import app
from isoline.core import edgar, loaders, providers, storage
from isoline.core.dcf import run_dcf
from isoline.core.engines.statements import StatementsEngine
from isoline.core.errors import ProviderUnavailableError, RateLimitError
from isoline.core.labels import quote, series
from isoline.core.research import windows
from isoline.core.scanner import IsolineScanner
from isoline.sdk import reverse, value


def company(**info):
    fin = synthetic()
    fin["info"] = {**fin["info"], "currency": "USD", "financialCurrency": "USD", **info}
    return fin


def scan(fin):
    with patch("isoline.core.scanner.load_financials", return_value=fin):
        return IsolineScanner().scan("ACME")


def test_missing_total_liabilities_follow_from_the_balance_sheet_identity():
    fin = company()
    expected = scan(company())
    reported = fin["balance_sheet"].loc["Total Liabilities Net Minority Interest"]
    fin["balance_sheet"].loc["Total Equity Gross Minority Interest"] = fin["balance_sheet"].loc["Total Assets"] - reported
    fin["balance_sheet"] = fin["balance_sheet"].drop("Total Liabilities Net Minority Interest")
    result = scan(fin)
    assert result.health.altman_z == pytest.approx(expected.health.altman_z)
    assert result.health.debt_to_equity == pytest.approx(expected.health.debt_to_equity)
    line = next(ln for ln in StatementsEngine().run(fin).balance if ln.key == "total_liabilities")
    assert line.computed and line.values == pytest.approx(reported.tolist())
    # Shareholders' equity alone leaves out minority interests, so it is not enough.
    fin["balance_sheet"] = fin["balance_sheet"].drop("Total Equity Gross Minority Interest")
    assert series(fin["balance_sheet"], "total_liabilities") is None


def test_mixed_currency_multiple_is_withheld():
    result = scan(company(currency="INR", enterpriseToEbitda=903.0, priceToBook=4.5, marketCap=4e12))
    assert result.valuation.ev_ebitda is None and result.growth.fcf_yield is None
    assert result.valuation.pb_ratio == 4.5
    assert any("currencies differ" in n for n in result.notes)


def test_pence_quotes_become_pounds():
    assert quote({"currency": "GBp", "currentPrice": 450}) == (4.5, "GBP")
    assert quote({"currency": "USD", "regularMarketPrice": 450}) == (450, "USD")
    pence = company(currency="GBp", financialCurrency="GBP", currentPrice=2000.0, marketCap=2e9)
    pounds = company(currency="GBP", financialCurrency="GBP", currentPrice=20.0, marketCap=2e9)
    a, b = scan(pence), scan(pounds)
    assert a.dcf["price"] == 20 and a.dcf["margin_of_safety"] == b.dcf["margin_of_safety"]
    assert a.growth.fcf_yield == b.growth.fcf_yield is not None
    with patch("isoline.core.loaders.load_financials", return_value=pence):
        assert value("ACME").price == 20 and reverse("ACME").price == 20


def test_per_share_values_count_every_share_class():
    one = run_dcf(company(sharesOutstanding=1e8), "ACME")
    both = run_dcf(company(sharesOutstanding=1e8, impliedSharesOutstanding=2e8), "ACME")
    assert both.per_share == pytest.approx(one.per_share / 2)


def test_price_to_book_for_another_share_class_is_recalculated():
    fin = company(marketCap=2e9, priceToBook=0.001)
    equity = fin["balance_sheet"].loc["Stockholders Equity"].iloc[0]
    result = scan(fin)
    assert result.valuation.pb_ratio == pytest.approx(2e9 / equity)
    assert result.provenance["pb_ratio"]["basis"] == "derived"
    assert any("P/B" in n for n in result.notes)


def test_graham_number_needs_matching_share_units():
    fin = company()
    shares = fin["balance_sheet"].loc["Ordinary Shares Number"]
    fin["income_stmt"].loc["Diluted EPS"] = fin["income_stmt"].loc["Net Income"] / shares
    assert scan(fin).score_history[-1]["metrics"]["graham_number"] > 0
    fin["income_stmt"].loc["Diluted EPS"] *= 5  # per depositary receipt of five shares
    last = scan(fin).score_history[-1]
    assert last["metrics"]["graham_number"] is None and "share units" in last["reasons"]["graham_number"]


@pytest.mark.parametrize("source", ["Yahoo Finance (via yfinance)", "SEC EDGAR (annual 10-K XBRL facts)"])
def test_short_fiscal_year(source):
    fin = {**company(), "source": source}
    dates = pd.to_datetime(["2024-06-30", "2023-12-31", "2022-12-31", "2021-12-31"])
    for key in ("income_stmt", "balance_sheet", "cashflow"):
        fin[key] = fin[key].copy()
        fin[key].columns = dates
    result = scan(fin)
    with patch("isoline.core.loaders.load_financials", return_value=fin):
        dcf = value("ACME", growth=0.05)
    if source.startswith("SEC"):  # those facts are full-year flows by construction
        assert result.quality.fcf is not None
        return
    assert any("182 days" in n for n in result.notes) and any("182 days" in n for n in dcf.notes)
    assert result.quality.fcf is None and result.quality.dso_days is None and dcf.equity_value is None
    assert result.health.current_ratio is not None  # balance sheet measures still stand
    assert windows(fin)[1][1]["income_stmt"].notna().any().any()


def test_missing_year_gives_scan_and_value_the_same_answer():
    fin = company()
    dates = pd.to_datetime(["2024-12-31", "2023-12-31", "2021-12-31", "2020-12-31"])
    for key in ("income_stmt", "balance_sheet", "cashflow"):
        fin[key] = fin[key].copy()
        fin[key].columns = dates
    with patch("isoline.core.loaders.load_financials", return_value=fin):
        assert value("ACME").to_dict() == scan(fin).dcf


def test_missing_profile_is_reported_and_not_cached():
    fin = {**synthetic(), "info": {}, "source": "Yahoo Finance (via yfinance)"}
    assert any("no company profile" in n for n in scan(fin).notes)
    source = Mock()
    source.name = "sample"
    source.fetch.return_value = fin
    providers.fetch("ACME", source)
    assert storage.cache_info() == (0, 0)


def test_quarterly_provider_chatter_stays_out_of_output(capsys):
    class Noisy:
        def __init__(self, _ticker):
            data = synthetic()
            self.quarterly_income_stmt = data["income_stmt"]
            self.quarterly_balance_sheet = data["balance_sheet"]
            self.quarterly_cashflow = data["cashflow"]

        @property
        def info(self):
            print("HTTP Error 401")
            return {"symbol": "ACME"}

    with patch("isoline.core.loaders._import_yfinance", return_value=Mock(Ticker=Noisy)):
        providers.fetch("ACME", "yahoo", quarterly=True)
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""


def test_sec_refusal_explains_the_contact_setting(monkeypatch):
    def refuse(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", None, None)

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    monkeypatch.delenv("ISOLINE_CONTACT", raising=False)
    monkeypatch.delenv("TELMUS_CONTACT", raising=False)
    with pytest.raises(ProviderUnavailableError) as sec:
        edgar.load_edgar("AAPL")
    assert "ISOLINE_CONTACT" in sec.value.hint
    monkeypatch.setattr(loaders, "_load_data_with_retry", Mock(side_effect=RateLimitError("429")))
    with pytest.raises(RateLimitError) as yahoo:
        loaders.load_financials("AAPL")
    assert "ISOLINE_CONTACT" in yahoo.value.hint and "rate-limiting" in yahoo.value.hint
    monkeypatch.setenv("ISOLINE_CONTACT", "someone@example.org")
    with pytest.raises(ProviderUnavailableError) as declared:
        edgar.load_edgar("AAPL")
    assert "ISOLINE_CONTACT" not in declared.value.hint


def test_csv_exports_name_period_currency_and_source(tmp_path):
    fin = {**company(), "source": "Sample source"}
    out, portfolio = tmp_path / "scan.csv", tmp_path / "portfolio.csv"
    with (
        patch("isoline.core.loaders.load_financials", return_value=fin),
        patch("isoline.core.scanner.load_financials", return_value=fin),
    ):
        runner = CliRunner()
        assert runner.invoke(app, ["scan", "ACME", "--no-report", "--export", str(out)]).exit_code == 0
        assert runner.invoke(app, ["powerbi", "ACME", "--export", str(portfolio)]).exit_code == 0
    with out.open(encoding="utf-8") as handle:
        summary = {r["Metric"]: r["Value"] for r in csv.DictReader(handle) if r["Category"] == "Summary"}
    assert summary["Fiscal Period"] == "2024-12-31" and summary["Reporting Currency"] == "USD"
    assert summary["Source"] == "Sample source"
    with portfolio.open(encoding="utf-8") as handle:
        (row,) = csv.DictReader(handle)
    assert (row["Fiscal_Period"], row["Reporting_Currency"], row["Source"]) == ("2024-12-31", "USD", "Sample source")
