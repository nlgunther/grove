"""
text_to_ics/adapter.py

Maps an EventSpec (extraction's output) onto a CalendarEvent
(shared.calendar's input) — the one place the two halves meet.
"""
import hashlib
from datetime import timedelta

from shared.calendar.ics_writer import CalendarEvent
from .models import EventSpec

_UID_NAMESPACE = "text-to-ics"

# Applied when an extractor leaves `end` unset. Without a DTEND, Google
# Calendar imports a timed event as zero-length.
DEFAULT_DURATION = timedelta(hours=1)


def to_calendar_event(spec: EventSpec, default_duration: timedelta = DEFAULT_DURATION) -> CalendarEvent:
    """Convert an EventSpec to a CalendarEvent with a deterministic UID.

    The UID is a hash of title + start time, not a random UUID — running
    the same input twice produces the same UID, so re-importing the
    resulting .ics into Google Calendar updates the existing event
    instead of duplicating it. A timed event with no ``end`` lasts
    ``default_duration``; an all-day event with no ``end`` stays one day.

    Example:
        to_calendar_event(EventSpec("Dentist", datetime(2026, 6, 1, 15, 0)))
        # → CalendarEvent(uid="a1b2c3...@text-to-ics", title="Dentist", ...)
    """
    return CalendarEvent(
        uid=_deterministic_uid(spec),
        title=spec.title,
        start_date=spec.start.date() if spec.all_day else spec.start,
        end_date=_end_date(spec, default_duration),
        description=spec.description,
        location=spec.location,
        all_day=spec.all_day,
    )


def _end_date(spec: EventSpec, default_duration: timedelta):
    if spec.all_day:
        return spec.end.date() if spec.end else None
    return spec.end or spec.start + default_duration


def _deterministic_uid(spec: EventSpec) -> str:
    basis = f"{spec.title}|{spec.start.isoformat()}"
    digest = hashlib.sha256(basis.encode()).hexdigest()[:16]
    return f"{digest}@{_UID_NAMESPACE}"
