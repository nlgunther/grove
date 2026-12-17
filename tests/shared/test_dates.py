"""Tests for shared.dates.parse_date compact-date support."""
from datetime import date

import pytest
from shared.dates import parse_date


def test_compact_iso_date():
    assert parse_date("20270419") == "2027-04-19"


@pytest.mark.parametrize("bad", ["2027419", "20271399", "202704190"])
def test_malformed_compact_dates_return_none(bad):
    assert parse_date(bad) is None


@pytest.mark.parametrize("text, expected", [
    ("jan 6", "2027-01-06"),            # past this year → next year
    ("Jan.6", "2027-01-06"),
    ("dec 25", "2026-12-25"),
    ("December 7", "2026-12-07"),       # today counts
    ("sept 3, 2030", "2030-09-03"),
    ("feb 29 2028", "2028-02-29"),
    ("wed", "2026-12-09"),
    ("Thurs.", "2026-12-10"),
    ("monday", "2026-12-14"),           # never today
])
def test_month_names_and_weekday_abbreviations(text, expected):
    assert parse_date(text, today=date(2026, 12, 7)) == expected   # a Monday


@pytest.mark.parametrize("bad", ["feb 30", "feb 29 2027", "jan 32", "janx 6"])
def test_impossible_month_name_dates_return_none(bad):
    assert parse_date(bad, today=date(2026, 12, 7)) is None
