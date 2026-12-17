"""
shared/dates.py
===============
Natural language date parsing, shared by both tools.

Previously lived in smart_scheduler/services/task_service.py.
Manifest Manager's --due flag now resolves through this module so
both tools accept the same date expressions.

Supported formats
-----------------
  today / tomorrow / yesterday
  +N                           (N days from today)
  monday … sunday              (next occurrence of that weekday;
                                also mon/tue/tues/wed/weds/thu/thur/thurs/
                                fri/sat/sun, with or without a trailing ".")
  Jan 6 / Jan.6 / January 6    (month name + day; with no year, the next
  Jan 6, 2027 / Jan 6 2027      occurrence on or after today)
  YYYY-MM-DD                   (ISO 8601, returned as-is)
  YYYYMMDD                     (compact ISO)
  MM/DD/YYYY                   (US format)

All other input returns None; callers decide how to handle it.
"""

from __future__ import annotations
import re
from datetime import date as _date, datetime, timedelta
from typing import Optional

# English names are spelled out rather than taken from the calendar module,
# whose names follow the process locale.
WEEKDAY_NAMES = ("monday", "tuesday", "wednesday", "thursday",
                 "friday", "saturday", "sunday")
_MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july",
                "august", "september", "october", "november", "december")

# Every word naming a weekday (0 = Monday) or month (1 = January). Single
# source for parse_date and for the regexes text_to_ics builds from it.
WEEKDAY_WORDS: dict[str, int] = {
    **{name: i for i, name in enumerate(WEEKDAY_NAMES)},
    **{name[:3]: i for i, name in enumerate(WEEKDAY_NAMES)},
    "tues": 1, "weds": 2, "thur": 3, "thurs": 3,
}
MONTH_WORDS: dict[str, int] = {
    **{name: i for i, name in enumerate(_MONTH_NAMES, start=1)},
    **{name[:3]: i for i, name in enumerate(_MONTH_NAMES, start=1)},
    "sept": 9,
}


def _alternation(words) -> str:
    # Longest first, so "thursday" is tried before "thu".
    return "|".join(sorted(words, key=len, reverse=True))


WEEKDAY_PATTERN = rf"\b(?:{_alternation(WEEKDAY_WORDS)})\b\.?"
# "Jan 6", "Jan.6", "January 6, 2027", "jan 6 2027" — year optional.
MONTH_DAY_PATTERN = (
    rf"\b(?P<month>{_alternation(MONTH_WORDS)})\b\.?\s*"
    r"(?P<day>\d{1,2})(?:,?\s*(?P<year>\d{4}))?\b"
)
_MONTH_DAY_RE = re.compile(MONTH_DAY_PATTERN)


def today_str() -> str:
    """Return today's date as ISO 8601 (``"YYYY-MM-DD"``).

    Single source of truth for all last_modified stamping.

    Example::

        today_str()  # "2026-04-15"
    """
    return datetime.now().date().isoformat()


def parse_date(date_str: Optional[str], *, today: Optional["_date"] = None) -> Optional[str]:
    """Parse a natural language or formatted date string to ISO 8601.

    Args:
        date_str: Input date expression (case-insensitive).
        today: Reference date for relative phrases ("tomorrow", "+3",
            a weekday name). Defaults to the real current date — pass
            this explicitly for deterministic tests or to resolve
            relative phrasing against a date other than "now".

    Returns:
        ISO date string ``"YYYY-MM-DD"``, or ``None`` if unrecognised.

    Examples::

        parse_date("today")        # "2026-04-14"
        parse_date("tomorrow")     # "2026-04-15"
        parse_date("+3")           # "2026-04-17"
        parse_date("monday")       # next Monday
        parse_date("2026-06-15")   # "2026-06-15"
        parse_date("06/15/2026")   # "2026-06-15"
        parse_date("jan 6")        # next Jan 6 on or after today
        parse_date("wed")          # next Wednesday
        parse_date("not-a-date")   # None
        parse_date(None)           # None
    """
    if not date_str:
        return None

    date_str = str(date_str).strip().lower()
    today = today or datetime.now().date()

    # Relative keywords
    if date_str == "today":
        return today.isoformat()
    if date_str == "tomorrow":
        return (today + timedelta(days=1)).isoformat()
    if date_str == "yesterday":
        return (today - timedelta(days=1)).isoformat()

    # +N days
    if date_str.startswith("+") and date_str[1:].isdigit():
        return (today + timedelta(days=int(date_str[1:]))).isoformat()

    # Weekday names — always returns the *next* occurrence, never today
    weekday = WEEKDAY_WORDS.get(date_str.rstrip("."))
    if weekday is not None:
        days_ahead = (weekday - today.weekday()) % 7 or 7
        return (today + timedelta(days=days_ahead)).isoformat()

    month_day = _MONTH_DAY_RE.fullmatch(date_str)
    if month_day:
        return _resolve_month_day(month_day, today)

    # ISO 8601
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        pass

    # US format
    try:
        return datetime.strptime(date_str, "%m/%d/%Y").date().isoformat()
    except ValueError:
        pass

    # Compact ISO ("20270419"). The length check matters: strptime("%Y%m%d")
    # would also accept ambiguous short forms like "2027419".
    if re.fullmatch(r"\d{8}", date_str):
        try:
            return datetime.strptime(date_str, "%Y%m%d").date().isoformat()
        except ValueError:
            pass

    return None


def _resolve_month_day(match: re.Match, today: "_date") -> Optional[str]:
    """Resolve a month-name date; without a year, take the next occurrence.

    Example (today = 2026-12-07)::

        "jan 6"        # "2027-01-06"  (already past this year)
        "dec 25"       # "2026-12-25"
        "feb 30 2027"  # None          (no such day)
    """
    month, day = MONTH_WORDS[match["month"]], int(match["day"])
    try:
        if match["year"]:
            return _date(int(match["year"]), month, day).isoformat()
        candidate = _date(today.year, month, day)
        if candidate < today:
            candidate = _date(today.year + 1, month, day)
        return candidate.isoformat()
    except ValueError:
        return None
