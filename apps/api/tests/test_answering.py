"""Deterministic answering (Phase 3c): safety rules, hours, facts, chunking, query terms."""

from datetime import UTC, datetime

import pytest

from app.services.answering import facts as f
from app.services.answering import hours as h
from app.services.answering.chunking import MAXIMUM, chunk_text
from app.services.answering.retrieval import query_terms
from app.services.answering.safety import (
    DEFAULT_EMERGENCY,
    asks_for_medical_advice,
    emergency_reply,
    is_emergency,
)

HOURS = {
    "weekly": [
        {
            "day": d,
            "closed": False,
            "ranges": [{"open": "08:00", "close": "13:00"}, {"open": "14:00", "close": "17:00"}],
        }
        for d in ("mon", "tue", "wed", "thu", "fri")
    ]
    + [
        {"day": "sat", "closed": False, "ranges": [{"open": "09:00", "close": "13:00"}]},
        {"day": "sun", "closed": True, "ranges": []},
    ],
    "exceptions": [{"date": "2026-12-25", "closed": True, "ranges": [], "note": "Christmas Day"}],
}
FACTS = f.ClinicFacts(
    clinic="Lekki Eye Clinic",
    profile={
        "public_phone": "+234 801 000 0000",
        "public_email": "hello@clinic.example.com",
        "emergency_guidance": "Go to Lagos Island General Hospital emergency unit.",
        "website_url": "https://clinic.example.com",
    },
    branches=[
        {
            "name": "Lekki",
            "address": "1 Admiralty Way",
            "city": "Lagos",
            "timezone": "Africa/Lagos",
            "opening_hours": HOURS,
        }
    ],
    services=[
        {
            "name": "Comprehensive eye examination",
            "description": "Full eye health check",
            "duration_minutes": 45,
            "price_note": "From NGN 15,000",
        },
        {"name": "Contact lens fitting", "price_note": None},
    ],
)


# ----- safety rules -------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "I suddenly lost vision in my left eye",
        "my eyesight went dark suddenly",
        "I can't see out of my right eye",
        "bleach splashed in my eye",
        "Chemical got into my eyes at work",
        "my son was hit in the eye with a ball",
        "I see flashes and lots of new floaters",
        "there is a curtain over my vision",
        "severe eye pain and headache",
        "my eye is bleeding",
        "this is an emergency",
    ],
)
def test_emergencies_are_detected(text):
    assert is_emergency(text)


@pytest.mark.parametrize(
    "text",
    [
        "What are your opening hours?",
        "How much is an eye test?",
        "Do you sell contact lenses?",
        "Can I book for Saturday?",
        "Where are you located?",
        "My vision is blurry when reading, do you do eye tests?",
        "Do you open suddenly on public holidays?",
    ],
)
def test_ordinary_questions_are_not_emergencies(text):
    assert not is_emergency(text)


@pytest.mark.parametrize(
    "text",
    [
        "What drops should I use for red eyes?",
        "Should I stop taking my glaucoma medication?",
        "Do I have cataracts?",
        "Is this conjunctivitis?",
        "What dosage of atropine is right?",
        "Can you diagnose my blurry vision?",
    ],
)
def test_medical_advice_requests_are_detected(text):
    assert asks_for_medical_advice(text)


@pytest.mark.parametrize(
    "text",
    [
        "Do you treat glaucoma patients?",
        "How much is a cataract consultation?",
        "What are your opening hours?",
    ],
)
def test_service_questions_are_not_medical_advice(text):
    assert not asks_for_medical_advice(text)


def test_emergency_reply_prefers_clinic_guidance_and_includes_phone():
    reply = emergency_reply("Go to Lagos Island General Hospital.", "+234 801 000 0000")
    assert "Lagos Island General Hospital" in reply and "+234 801 000 0000" in reply
    assert DEFAULT_EMERGENCY in emergency_reply(None, None)


# ----- opening hours ------------------------------------------------------------------------------
def test_weekly_summary_groups_identical_days():
    assert h.weekly_summary(HOURS) == (
        "Mon–Fri 08:00–13:00, 14:00–17:00; Sat 09:00–13:00; Sun closed"
    )


def test_holiday_exception_overrides_weekday():
    is_open, _, note = h.hours_on(HOURS, datetime(2026, 12, 25).date())  # a Friday
    assert (is_open, note) == (False, "Christmas Day")


def test_open_now_respects_branch_timezone_and_lunch_break():
    # 12:30 UTC = 13:30 in Lagos (UTC+1): lunch break on a Monday.
    lagos = h.local_now("Africa/Lagos", datetime(2026, 11, 23, 12, 30, tzinfo=UTC))
    assert h.open_now(HOURS, lagos) is False
    lagos = h.local_now("Africa/Lagos", datetime(2026, 11, 23, 13, 30, tzinfo=UTC))  # 14:30
    assert h.open_now(HOURS, lagos) is True


# ----- facts --------------------------------------------------------------------------------------
MONDAY_NOON_UTC = datetime(2026, 11, 23, 11, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What are your opening hours?", "Mon–Fri 08:00–13:00, 14:00–17:00"),
        ("Are you open on Saturday?", "open 09:00–13:00 on Saturday"),
        ("Are you open tomorrow?", "on Tuesday 24 November"),
        ("Are you open now?", "open now"),
        ("What is your phone number?", "+234 801 000 0000"),
        ("Where are you located?", "1 Admiralty Way, Lagos"),
        ("How much is a comprehensive eye examination?", "From NGN 15,000"),
        ("What services do you offer?", "Contact lens fitting"),
    ],
)
def test_fact_answers_come_from_published_data(question, expected):
    answer, _ = f.answer_from_facts(FACTS, question, MONDAY_NOON_UTC)
    assert answer is not None and expected in answer


def test_unpublished_facts_are_not_invented():
    empty = f.ClinicFacts(clinic="New Clinic")
    answer, found = f.answer_from_facts(
        empty, "What are your opening hours and phone?", MONDAY_NOON_UTC
    )
    assert "hasn't published" in answer
    assert set(found) >= {"hours", "contact"}


def test_missing_price_is_not_invented():
    answer, _ = f.answer_from_facts(FACTS, "How much is contact lens fitting?", MONDAY_NOON_UTC)
    assert "has not published a price" in answer


@pytest.mark.parametrize(
    "question", ["Are contact lens trials free?", "Can I return opened contact lenses?"]
)
def test_contact_lenses_are_not_a_contact_details_question(question):
    assert "contact" not in f.intents(question)


def test_non_fact_questions_fall_through():
    assert (
        f.answer_from_facts(FACTS, "Do you accept HMO insurance plans?", MONDAY_NOON_UTC)[0] is None
    )


# ----- chunking and query terms ------------------------------------------------------------------
def test_chunks_respect_size_and_keep_all_text():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 120 for i in range(10))
    chunks = chunk_text(text)
    assert len(chunks) > 1 and all(len(c) <= MAXIMUM for c in chunks)
    assert "".join(chunks).count("Paragraph") == 10
    assert chunk_text("x" * 10_000) and all(len(c) <= MAXIMUM for c in chunk_text("x" * 10_000))


@pytest.mark.parametrize(
    ("question", "terms"),
    [
        ("Do you accept HMO plans?", ["accept", "hmo", "plans"]),
        ("x' | !(:* <-> & ;drop table", ["drop", "table"]),
        ("hi", []),
    ],
)
def test_query_terms_are_plain_words_only(question, terms):
    assert query_terms(question) == terms


# ----- booking requests typed into the chat ------------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "I want to book an appointment",
        "i want to book",
        "Can I book an eye test for my son?",
        "How do I book?",
        "please book me in for tomorrow",
        "I'd like to make an appointment",
        "I need an appointment",
        "We would like to come in next week",
        "I need to see the optometrist",
        "I wan book appointment",
        "Do you have any appointments available on Friday?",
        "Book appointment",
        "booking",
        "Schedule a consultation please",
    ],
)
def test_booking_requests_are_recognised(text):
    from app.services.answering.booking_intent import wants_to_book

    assert wants_to_book(text)


@pytest.mark.parametrize(
    "text",
    [
        "Do I need an appointment?",
        "Do I need to book before coming?",
        "Is booking required for an eye test?",
        "Can I walk in without an appointment?",
        "I want to cancel my appointment",
        "Can I reschedule my booking?",
        "I booked yesterday, what should I bring?",
        "Do you do children's eye tests?",
        "What are your opening hours?",
        "How much is an eye examination?",
    ],
)
def test_other_messages_are_not_booking_requests(text):
    from app.services.answering.booking_intent import wants_to_book

    assert not wants_to_book(text)


def test_booking_request_with_another_question_still_gets_that_answer():
    from app.services.answering.booking_intent import asks_something_else

    assert asks_something_else("When do you open? I want to book.")
    assert asks_something_else("How much is it to book an eye test?")
    assert not asks_something_else("I want to book an appointment for tomorrow")


# ----- price questions name only the matching services (2026-12-04) -------------------------------
DEMO_SERVICES = f.ClinicFacts(
    clinic="ZUVOORA Demo Eye Clinic",
    services=[
        {"name": "Comprehensive eye examination", "category": "Eye examinations",
         "duration_minutes": 30, "price_note": "₦15,000"},
        {"name": "Children's eye test", "category": "Eye examinations",
         "duration_minutes": 30, "price_note": "₦10,000"},
        {"name": "Contact lens fitting", "category": "Contact lenses",
         "duration_minutes": 45, "price_note": "₦20,000, including trial lenses"},
        {"name": "Glaucoma screening", "category": "Screening",
         "duration_minutes": 30, "price_note": "₦18,000"},
        {"name": "Diabetic eye screening", "category": "Screening",
         "duration_minutes": 30, "price_note": None},
        {"name": "Glasses and frames", "category": "Optical shop",
         "price_note": "Frames from ₦25,000; lenses priced separately"},
    ],
)


@pytest.mark.parametrize(
    ("question", "expected", "not_expected"),
    [
        ("How much is an eye test?",
         ["Comprehensive eye examination: ₦15,000", "Children's eye test: ₦10,000"],
         ["Glaucoma", "Contact lens", "Glasses"]),
        ("How much is an eye test for my daughter?", ["Children's eye test: ₦10,000"],
         ["Comprehensive"]),
        ("How much is a check-up for my son?", ["Children's eye test: ₦10,000"], ["Comprehensive"]),
        ("What does a contact lens fitting cost?", ["Contact lens fitting: ₦20,000"], ["Glasses"]),
        ("How much are spectacles?", ["Glasses and frames: Frames from ₦25,000"], ["Contact"]),
        ("How much do you charge for glaucoma tests?", ["Glaucoma screening: ₦18,000"],
         ["Comprehensive", "Children"]),
    ],
)
def test_price_questions_name_only_the_matching_services(question, expected, not_expected):
    answer, found = f.answer_from_facts(DEMO_SERVICES, question, MONDAY_NOON_UTC)
    assert "services" in found
    for text in expected:
        assert text in answer
    for text in not_expected:
        assert text not in answer


def test_a_matched_service_without_a_price_says_so():
    answer, _ = f.answer_from_facts(
        DEMO_SERVICES, "How much is diabetic screening?", MONDAY_NOON_UTC
    )
    assert answer == "Diabetic eye screening: the clinic has not published a price for this."


def test_general_price_questions_still_list_every_service():
    answer, _ = f.answer_from_facts(DEMO_SERVICES, "What are your prices?", MONDAY_NOON_UTC)
    assert answer.startswith("ZUVOORA Demo Eye Clinic offers:")
    assert "Children's eye test (₦10,000)" in answer and "Glaucoma screening (₦18,000)" in answer
