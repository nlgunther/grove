"""
text_to_ics/heuristic_extractor.py

Offline, no-API extractor built on shared.dates.parse_date. Handles the
simple case well ("call the dentist tomorrow at 3pm") and nothing more
ambiguous than that — it's the free/fast/deterministic option, meant to
be swappable with an LLM-backed extractor (see llm_extractor.py) rather
than a lesser version of it.

Contract: one event per non-blank input line. Each line must contain a
recognizable date phrase: an absolute date (month name + day such as
"Jan 6" / "Jan.6" / "January 6, 2027", ISO, US-format, or compact
YYYYMMDD) or a relative one (today/tomorrow/+N/a weekday name spelled out
in full). An absolute date wins over a relative phrase on the same line.
A weekday written right beside an absolute date ("Wed Jan.6",
"1/6/2027 (Wed)") is a cross-check: it must agree with the date, or the
line raises. A time-of-day phrase ("3pm", "15:00", "12:55", "noon",
"midnight") is optional and defaults to 9:00 AM local time when absent.
Anything else in the line becomes the title.

Example:
    "Adam fundate Wed Jan.6 at 1:30pm"
    # → EventSpec(title="Adam fundate", start=2027-01-06 13:30)
"""
import re
from datetime import date, datetime, time

from shared.dates import (
    MONTH_DAY_PATTERN, WEEKDAY_NAMES, WEEKDAY_PATTERN, WEEKDAY_WORDS, parse_date,
)
from .models import EventSpec

_ABSOLUTE_DATE = (
    rf"{MONTH_DAY_PATTERN}|\b(?:\d{{4}}-\d{{2}}-\d{{2}}|\d{{8}}|\d{{1,2}}/\d{{1,2}}/\d{{4}})\b"
)
# A weekday right beside an absolute date qualifies that date rather than
# naming a second one; abbreviations ("Wed") are only recognized here, so a
# title word like "Sun" in "Sun Valley trip tomorrow" is never read as a date.
_ABSOLUTE_DATE_RE = re.compile(
    rf"(?:(?P<before>{WEEKDAY_PATTERN})[\s,]*)?"
    rf"(?P<date>{_ABSOLUTE_DATE})"
    rf"(?:[\s,]*\(?(?P<after>{WEEKDAY_PATTERN})\)?)?",
    re.IGNORECASE,
)
# "+2" doesn't get a \b before the "+" (a space and a "+" are both
# non-word characters, so there's no word-boundary transition between
# them) -- so it's pulled out of the \b(...)\b group as its own
# alternative rather than silently failing to match.
_RELATIVE_DATE_RE = re.compile(
    rf"\b(?:today|tomorrow|yesterday|{'|'.join(WEEKDAY_NAMES)})\b|\+\d+",
    re.IGNORECASE,
)
# "3pm" / "9:30am" (12-hour) or "15:00" / "12:55" (24-hour, colon required so
# a bare number is never mistaken for a time).
_TIME_RE = re.compile(
    r"\b(\d{1,2})(?::(\d{2})(?!\d)|(?=\s*(?:am|pm)\b))\s*(am|pm)?\b",
    re.IGNORECASE,
)
_NOON_RE = re.compile(r"\bnoon\b", re.IGNORECASE)
_MIDNIGHT_RE = re.compile(r"\bmidnight\b", re.IGNORECASE)

_DEFAULT_HOUR = 9  # when a line gives a date but no time


class HeuristicExtractor:
    """No-API extractor: date-table + regex, one event per line."""

    def extract(self, text: str, *, reference: datetime) -> list[EventSpec]:
        specs = []
        for line in text.splitlines():
            line = line.strip()
            if line:
                specs.append(self._extract_line(line, reference))
        return specs

    def _extract_line(self, line: str, reference: datetime) -> EventSpec:
        event_date, date_span = self._extract_date(line, reference)
        event_time, time_span = self._extract_time(line)
        title = self._strip_tokens(line, date_span, time_span)

        start = datetime.combine(event_date, event_time, tzinfo=reference.tzinfo)
        return EventSpec(title=title, start=start, all_day=False)

    @staticmethod
    def _extract_date(line: str, reference: datetime) -> tuple[date, tuple[int, int]]:
        absolute = _ABSOLUTE_DATE_RE.search(line)
        match = absolute or _RELATIVE_DATE_RE.search(line)
        if not match:
            raise ValueError(
                f"No recognizable date in: {line!r} (try today/tomorrow/+N/"
                "a weekday name/Jan 6/an ISO, compact or US date)"
            )
        token = absolute["date"] if absolute else match.group(0)
        iso_date = parse_date(token, today=reference.date())
        if iso_date is None:
            raise ValueError(f"Invalid date {token!r} in: {line!r}")
        event_date = date.fromisoformat(iso_date)

        if absolute:
            for word in filter(None, (absolute["before"], absolute["after"])):
                if WEEKDAY_WORDS[word.lower().rstrip(".")] != event_date.weekday():
                    raise ValueError(
                        f"{word!r} doesn't match {event_date:%a %Y-%m-%d} in: {line!r}"
                    )
        return event_date, match.span()

    def _extract_time(self, line: str):
        m = _TIME_RE.search(line)
        if m:
            hour, minute, meridiem = int(m.group(1)), int(m.group(2) or 0), m.group(3)
            if meridiem:  # 12-hour clock: 12am -> 0, 12pm -> 12
                hour = hour % 12 + (12 if meridiem.lower() == "pm" else 0)
            try:
                return time(hour, minute), m.span()
            except ValueError:
                raise ValueError(f"Invalid time {m.group(0)!r} in: {line!r}") from None
        m = _NOON_RE.search(line)
        if m:
            return time(12, 0), m.span()
        m = _MIDNIGHT_RE.search(line)
        if m:
            return time(0, 0), m.span()
        return time(_DEFAULT_HOUR, 0), None

    @staticmethod
    def _strip_tokens(line: str, *spans) -> str:
        for span in sorted((s for s in spans if s), reverse=True):
            line = line[: span[0]] + line[span[1]:]
        # tidy up connector words and stray whitespace left behind
        line = re.sub(r"\b(on|at)\b", "", line, flags=re.IGNORECASE)
        return re.sub(r"\s{2,}", " ", line).strip(" ,.-")
