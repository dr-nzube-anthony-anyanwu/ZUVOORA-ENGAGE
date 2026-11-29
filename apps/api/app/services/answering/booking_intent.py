"""Recognise "I want to book an appointment" typed into the chat (no model involved).

A booking request opens the widget's booking steps, as the "Book an appointment" button does. It
is checked AFTER the emergency and medical-advice rules, so an emergency is never answered with a
booking form. Questions ABOUT booking ("Do I need an appointment?", "Can I walk in?") are left to
the normal answers, and so are cancel/reschedule requests (those use the provider's email links).
English and Nigerian Pidgin phrasings; deliberately simple: a miss costs one button click.
"""

from __future__ import annotations

import re

import psycopg

from app.services import entitlements

_OBJECT = (
    r"(appointments?|appt|visit|consultations?|slots?|sessions?|check-?ups?|exam(ination)?s?|"
    r"(eye )?tests?|screenings?|times?|me|myself|my (son|daughter|child|children|kids?|wife|"
    r"husband|mother|father|mum|mom|dad|family))"
)
_BOOKING = [
    # "book an appointment", "can I schedule an eye test", "I wan book appointment", "book me in"
    rf"\b(book|schedule|reserve|arrange)\b(\s+\S+){{0,4}}?\s+{_OBJECT}\b",
    # "make / get / set up / fix an appointment"
    r"\b(make|get|set up|fix|have)\s+(an?|my|the|one)?\s*appointment\b",
    # "I want to book", "we would like to come in", "I need to see the optometrist"
    r"\b(i|we)\s*(want|wan|wanna|would like|'?d like|need|wish|would love)\s+(to\s+)?"
    r"(book|schedule|come in|come for|visit you|see (a|an|the|your) (doctor|optometrist|"
    r"ophthalmologist|optician|eye (doctor|specialist)))\b",
    r"\b(i|we)\s*(want|wan|would like|'?d like|need)\s+(an?|one)\s+appointment\b",
    r"\b(can|could|may)\s+(i|we)\s+book\b",
    r"\bhow\s+(do|can)\s+(i|we)\s+book\b",
    # "any appointments available?", "free slots tomorrow?"
    r"\b(available|free|open)\s+(appointments?|slots?|times?)\b",
    r"\b(appointments?|slots?)\s+(available|free|open)\b",
    # A message that is only "Book", "Booking", "Appointment", "Book appointment" ...
    r"^\s*(please\s+)?(book(ing)?|appointments?|book (an? )?appointment)\s*(please)?\s*[.!?]*\s*$",
]
_BOOKING_RE = re.compile("|".join(f"(?:{p})" for p in _BOOKING), re.IGNORECASE)

# Not a request to book now: questions about whether booking is needed, and changes to a booking.
_NOT_BOOKING = [
    r"\b(cancel+(ed|ing|ation)?|reschedul\w*|postpone|move my|change my)\b",
    r"^\s*(do|does|is|are|must|should)\b.{0,60}\b(need|necessary|required|compulsory|have to|"
    r"walk[- ]?in)",
    r"\bwalk[- ]?ins?\b|\bwithout (an? )?(appointment|booking)\b",
]
_NOT_BOOKING_RE = re.compile("|".join(f"(?:{p})" for p in _NOT_BOOKING), re.IGNORECASE)

# Questions that need a real answer alongside the booking steps ("When do you open? I want to
# book."). Day words such as "tomorrow" are not here: in a booking request they mean "when".
_OTHER_QUESTION_RE = re.compile(
    r"\b(open|opening|opens|close|closing|closes|closed|hours?|price|prices|pricing|cost|costs|"
    r"how much|fees?|charges?|address|located|location|where|directions?|park(ing)?|phone|"
    r"number|e-?mail|website|insurance|hmo|pay(ment)?|bring)\b",
    re.IGNORECASE,
)


def wants_to_book(text: str) -> bool:
    return bool(_BOOKING_RE.search(text)) and not _NOT_BOOKING_RE.search(text)


def asks_something_else(text: str) -> bool:
    return bool(_OTHER_QUESTION_RE.search(text))


def booking_available(conn: psycopg.Connection) -> bool:
    """For widget-role transactions: may this clinic's visitors book online right now?"""
    has_types = conn.execute(
        "select exists (select 1 from public.appointment_types) as ok"
    ).fetchone()["ok"]
    return bool(
        has_types
        and entitlements.widget_has(conn, "booking")
        and not entitlements.widget_quota_reached(conn, "bookings")
    )


def booking_reply(clinic: str) -> str:
    return f"I can help you book an appointment at {clinic}. Choose what you'd like to book below."


def no_booking_reply(clinic: str, phone: str | None) -> str:
    call = f" You can also call {phone}." if phone else ""
    return (
        f"Online booking isn't available in this chat right now. I can ask the {clinic} team to "
        f"contact you to arrange an appointment.{call}"
    )
