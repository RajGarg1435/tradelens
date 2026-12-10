"""Tests for instrument loading and search."""

import pytest

from app.data.instruments import load_instruments, search_instruments

EQUITY_CSV = """SYMBOL,NAME OF COMPANY, SERIES, DATE OF LISTING, PAID UP VALUE, MARKET LOT, ISIN NUMBER, FACE VALUE
RELIANCE,Reliance Industries Limited,EQ,29-NOV-1995,10,1,INE002A01018,10
RELINFRA,Reliance Infrastructure Limited,EQ,01-JAN-1990,10,1,INE036A01016,10
TCS,Tata Consultancy Services Limited,EQ,25-AUG-2004,1,1,INE467B01029,1
GOLDIAM,Goldiam International Limited,EQ,01-JAN-2000,1,1,INE025B01025,1
"""

ETF_CSV = """Symbol,Underlying Asset,SecurityName,DateofListing,MarketLot,ISINNumber,FaceValue,ETF Underlying,Underlying Key
GOLDBEES,Gold,NIPINDETFGOLDBEES,19-Mar-07,1,INF204KB17I5,1,COMMODITY,GOLD
NIFTYBEES,Nifty 50,NIPINDETFNIFTYBEES,08-Jan-02,1,INF204KB14I2,1,EQUITY,Nifty 50
"""


@pytest.fixture
def instruments(tmp_path):
    equity_path = tmp_path / "equity.csv"
    etf_path = tmp_path / "etf.csv"
    equity_path.write_text(EQUITY_CSV, encoding="utf-8")
    etf_path.write_text(ETF_CSV, encoding="utf-8")
    return load_instruments(equity_path, etf_path)


def symbols(results) -> list[str]:
    return [instrument.symbol for instrument in results]


def test_equities_and_etfs_are_loaded_in_symbol_order(instruments):
    assert symbols(instruments) == [
        "GOLDBEES",
        "GOLDIAM",
        "NIFTYBEES",
        "RELIANCE",
        "RELINFRA",
        "TCS",
    ]


def test_kind_is_set_for_equities_and_etfs(instruments):
    kinds = {instrument.symbol: instrument.kind for instrument in instruments}

    assert kinds["TCS"] == "EQUITY"
    assert kinds["GOLDBEES"] == "ETF"


def test_company_names_are_cleaned(instruments):
    names = {instrument.symbol: instrument.name for instrument in instruments}

    assert names["RELIANCE"] == "Reliance Industries Limited"


def test_etf_name_includes_the_underlying_asset(instruments):
    names = {instrument.symbol: instrument.name for instrument in instruments}

    assert names["GOLDBEES"] == "NIPINDETFGOLDBEES (Gold)"


def test_exact_symbol_match_is_found_ignoring_case(instruments):
    assert symbols(search_instruments(instruments, "tcs")) == ["TCS"]


def test_symbol_prefix_returns_all_matches_in_order(instruments):
    assert symbols(search_instruments(instruments, "rel")) == [
        "RELIANCE",
        "RELINFRA",
    ]


def test_search_by_company_name(instruments):
    assert symbols(search_instruments(instruments, "tata")) == ["TCS"]


def test_gold_finds_both_symbols_starting_with_gold(instruments):
    assert symbols(search_instruments(instruments, "gold")) == [
        "GOLDBEES",
        "GOLDIAM",
    ]


def test_etf_is_found_through_its_underlying_asset_name(instruments):
    assert symbols(search_instruments(instruments, "nifty 50")) == ["NIFTYBEES"]


def test_exact_symbol_ranks_above_prefix_match(instruments):
    results = search_instruments(instruments, "goldbees")

    assert symbols(results)[0] == "GOLDBEES"


def test_empty_query_returns_nothing(instruments):
    assert search_instruments(instruments, "   ") == []


def test_unknown_query_returns_nothing(instruments):
    assert search_instruments(instruments, "zzzzzz") == []


def test_limit_caps_the_number_of_results(instruments):
    assert len(search_instruments(instruments, "rel", limit=1)) == 1