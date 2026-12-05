"""Multilingual NLU intent classifier, entity extractor, and deterministic validator for Geeni."""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
import re
from typing import Any

from app.schemas.geeni import BookingWorkflowState, GeeniIntent

SPECIALTY_MAP: dict[str, tuple[str, ...]] = {
    "Cardiology": (
        "cardiologist",
        "cardiology",
        "heart doctor",
        "heart specialist",
        "कार्डियोलॉजिस्ट",
        "हृदय रोग",
        "दिल के डॉक्टर",
        "ಕಾರ್ಡಿಯಾಲಜಿಸ್ಟ್",
        "ಹೃದಯ ತಜ್ಞ",
        "ಹೃದಯ ವೈದ್ಯ",
    ),
    "General Medicine": (
        "general physician",
        "general medicine",
        "general doctor",
        "physician",
        "जनरल फिजिशियन",
        "सामान्य चिकित्सक",
        "फिजिशियन",
        "ಜನರಲ್ ಫಿಸಿಶಿಯನ್",
        "ಸಾಮಾನ್ಯ ವೈದ್ಯ",
    ),
    "Dermatology": (
        "dermatologist",
        "dermatology",
        "skin doctor",
        "त्वचा विशेषज्ञ",
        "ಡರ್ಮಟಾಲಜಿಸ್ಟ್",
        "ಚರ್ಮ ತಜ್ಞ",
    ),
    "Pediatrics": (
        "pediatrician",
        "pediatrics",
        "child specialist",
        "बाल रोग",
        "ಮಕ್ಕಳ ವೈದ್ಯ",
    ),
    "Orthopedics": (
        "orthopedic",
        "orthopedics",
        "bone doctor",
        "हड्डी रोग",
        "ಮೂಳೆ ತಜ್ಞ",
    ),
    "Neurology": (
        "neurologist",
        "neurology",
        "न्यूरोलॉजिस्ट",
        "ನರರೋಗ",
    ),
    "Pulmonology": (
        "pulmonologist",
        "pulmonology",
        "lung doctor",
        "फेफड़े",
        "ಶ್ವಾಸಕೋಶ",
    ),
}

_STOP_WORDS_AFTER_DR = {
    "available",
    "availability",
    "today",
    "tomorrow",
    "at",
    "around",
    "on",
    "for",
    "in",
    "is",
    "कल",
    "आज",
    "उपलब्ध",
    "ನಾಳೆ",
    "ಇಂದು",
    "ಲಭ್ಯ",
}


@dataclass
class NLUResult:
    intent: GeeniIntent
    confidence: float
    entities: dict[str, Any] = field(default_factory=dict)
    validation_notes: list[str] = field(default_factory=list)


def extract_entities(message: str, reference_now: datetime | None = None) -> dict[str, Any]:
    """Extract specialty, doctor_name, date, time, location, ordinal_index, and confirmation."""
    now = reference_now or datetime.now(timezone.utc)
    text = message.strip()
    lower = text.lower()
    entities: dict[str, Any] = {}

    # 1. Specialty
    for canonical, aliases in SPECIALTY_MAP.items():
        if any(alias in lower or alias in text for alias in aliases):
            entities["specialty"] = canonical
            break

    # 2. Doctor name (English, Hindi, Kannada)
    dr_match = re.search(
        r"(?:dr\.?|डॉ\.?|ಡಾ\.?)\s+([A-Za-z\u0900-\u097F\u0C80-\u0CFF]+(?:\s+[A-Za-z\u0900-\u097F\u0C80-\u0CFF]+)?)",
        text,
        flags=re.IGNORECASE,
    )
    if dr_match:
        tokens = [
            tok
            for tok in dr_match.group(1).split()
            if tok.lower().strip(".,?!") not in _STOP_WORDS_AFTER_DR
        ]
        if tokens:
            entities["doctor_name"] = "Dr. " + " ".join(tokens[:2])

    # 3. Date
    iso_date = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    if iso_date:
        entities["date"] = iso_date.group(1)
    elif any(k in lower or k in text for k in ("day after tomorrow", "परसों", "ನಾಡಿದ್ದು")):
        entities["date"] = (now.date() + timedelta(days=2)).isoformat()
    elif any(k in lower or k in text for k in ("tomorrow", "tmrw", "कल", "ನಾಳೆ")):
        entities["date"] = (now.date() + timedelta(days=1)).isoformat()
    elif any(k in lower or k in text for k in ("today", "आज", "ಇಂದು")):
        entities["date"] = now.date().isoformat()

    # 4. Time (e.g. "11 AM", "11:30 pm", "14:00", "11 बजे", "11 ಗಂಟೆ")
    time_match = re.search(
        r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|बजे|ಗಂಟೆ(?:ಗೆ)?)\b",
        text,
        flags=re.IGNORECASE,
    )
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        meridiem = time_match.group(3).lower()
        if meridiem == "pm" and hour < 12:
            hour += 12
        elif meridiem == "am" and hour == 12:
            hour = 0
        elif meridiem in {"बजे", "ಗಂಟೆ", "ಗಂಟೆಗೆ"}:
            if any(w in text for w in ("शाम", "दोपहर", "ಸಂಜೆ", "ಮಧ್ಯಾಹ್ನ")) and hour < 12:
                hour += 12
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            entities["time"] = f"{hour:02d}:{minute:02d}"
    else:
        hhmm = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", text)
        if hhmm:
            entities["time"] = f"{int(hhmm.group(1)):02d}:{int(hhmm.group(2)):02d}"

    # 5. Location
    loc_match = re.search(r"\b(?:in|near|at)\s+([A-Za-z][A-Za-z\s]{2,30})$", text, flags=re.IGNORECASE)
    if loc_match:
        candidate_loc = loc_match.group(1).strip(" .?!")
        if candidate_loc.lower() not in {"morning", "afternoon", "evening", "am", "pm"}:
            entities["location"] = candidate_loc

    # 6. Ordinal slot selection
    ordinal_patterns: list[tuple[int, tuple[str, ...]]] = [
        (0, ("the first one", "first one", "1st", "first", "option 1", "पहला", "पहला वाला", "ಮೊದಲನೆಯದು", "ಮೊದಲ")),
        (1, ("the second one", "second one", "2nd", "second", "option 2", "दूसरा", "दूसरा वाला", "ಎರಡನೆಯದು", "ಎರಡನೇ")),
        (2, ("the third one", "third one", "3rd", "third", "option 3", "तीसरा", "ಮೂರನೆಯದು", "ಮೂರನೇ")),
    ]
    for idx, patterns in ordinal_patterns:
        if any(p in lower or p in text for p in patterns):
            entities["ordinal_index"] = idx
            break
    if "ordinal_index" not in entities and re.fullmatch(r"\s*[1-9]\s*", text):
        entities["ordinal_index"] = int(text.strip()) - 1

    # 7. Confirmation / negation
    yes_tokens = (
        "yes",
        "yes, book it",
        "yes book it",
        "book it",
        "confirm",
        "proceed",
        "go ahead",
        "हाँ",
        "हां",
        "बुक करें",
        "कन्फर्म",
        "ಹೌದು",
        "ಬುಕ್ ಮಾಡಿ",
        "ದೃಢೀಕರಿಸಿ",
    )
    no_tokens = ("no", "nope", "don't book", "do not book", "नहीं", "मत बुक", "ಬೇಡ", "ಬುಕ್ ಮಾಡಬೇಡಿ")
    if any(tok in lower or tok in text for tok in yes_tokens):
        entities["confirmed"] = True
    elif any(re.search(rf"(?:^|\b){re.escape(tok)}(?:\b|$)", lower) or tok in text for tok in no_tokens):
        entities["confirmed"] = False

    return entities


def _has_any(text: str, lower: str, phrases: tuple[str, ...]) -> bool:
    return any(p in lower or p in text for p in phrases)


def classify_and_validate_intent(
    message: str,
    *,
    workflow_state: BookingWorkflowState = BookingWorkflowState.IDLE,
    llm_suggested_intent: GeeniIntent | None = None,
    reference_now: datetime | None = None,
) -> NLUResult:
    """Classify multilingual natural-language request and deterministically validate intent."""
    text = message.strip()
    lower = text.lower()
    entities = extract_entities(text, reference_now=reference_now)
    notes: list[str] = []

    # Active workflow cancellation check
    cancel_workflow_phrases = (
        "cancel booking",
        "stop booking",
        "never mind",
        "forget it",
        "बुकिंग रद्द",
        "ಬುಕಿಂಗ್ ರದ್ದು",
    )
    if workflow_state != BookingWorkflowState.IDLE and (
        _has_any(text, lower, cancel_workflow_phrases)
        or lower in {"cancel", "stop", "रद्द", "ರದ್ದು"}
    ):
        return NLUResult(intent=GeeniIntent.CANCEL_WORKFLOW, confidence=0.98, entities=entities)

    # 1. Explicit existing-appointment intents (must be checked BEFORE generic booking/availability)
    next_appt_phrases = (
        "next appointment",
        "upcoming appointment",
        "when is my next",
        "अगला अपॉइंटमेंट",
        "मेरा अगला अपॉइंटमेंट",
        "ಮುಂದಿನ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್",
        "ನನ್ನ ಮುಂದಿನ ಅಪಾಯಿಂಟ್",
    )
    if _has_any(text, lower, next_appt_phrases):
        return NLUResult(intent=GeeniIntent.GET_NEXT_APPOINTMENT, confidence=0.97, entities=entities)

    status_appt_phrases = (
        "appointment confirmed",
        "appointment status",
        "status of my appointment",
        "is my appointment",
        "क्या मेरा अपॉइंटमेंट कन्फर्म",
        "अपॉइंटमेंट का स्टेटस",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ದೃಢೀಕರಿಸ",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಸ್ಥಿತಿ",
    )
    if _has_any(text, lower, status_appt_phrases):
        return NLUResult(intent=GeeniIntent.CHECK_APPOINTMENT_STATUS, confidence=0.96, entities=entities)

    list_appt_phrases = (
        "show my appointments",
        "my appointments",
        "what appointments do i have",
        "list my appointments",
        "view my appointments",
        "existing appointments",
        "मेरे अपॉइंटमेंट",
        "अपॉइंटमेंट दिखाओ",
        "मेरे कौन से अपॉइंटमेंट",
        "ನನ್ನ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳನ್ನು ತೋರಿಸಿ",
        "ನನಗೆ ಯಾವ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್",
    )
    if _has_any(text, lower, list_appt_phrases):
        return NLUResult(intent=GeeniIntent.LIST_MY_APPOINTMENTS, confidence=0.97, entities=entities)

    cancel_appt_phrases = (
        "cancel my appointment",
        "cancel appointment",
        "अपॉइंटमेंट रद्द",
        "अपॉइंटमेंट कैंसल",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ರದ್ದು",
    )
    if _has_any(text, lower, cancel_appt_phrases):
        return NLUResult(intent=GeeniIntent.CANCEL_APPOINTMENT, confidence=0.96, entities=entities)

    reschedule_phrases = (
        "reschedule",
        "change my appointment",
        "move my appointment",
        "रीशेड्यूल",
        "अपॉइंटमेंट बदल",
        "समय बदल",
        "ಮರುಹೊಂದಿಸಿ",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬದಲ",
    )
    if _has_any(text, lower, reschedule_phrases):
        return NLUResult(intent=GeeniIntent.RESCHEDULE_APPOINTMENT, confidence=0.96, entities=entities)

    # 2. Explicit new booking intents
    book_phrases = (
        "book a new appointment",
        "book an appointment",
        "book appointment",
        "book another appointment",
        "want to book",
        "schedule an appointment",
        "make an appointment",
        "need to see a doctor",
        "see a doctor",
        "अपॉइंटमेंट बुक",
        "नया अपॉइंटमेंट",
        "एक और अपॉइंटमेंट",
        "डॉक्टर से मिलना",
        "ಬುಕ್ ಮಾಡಿ",
        "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್",
        "ಹೊಸ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್",
        "ಇನ್ನೊಂದು ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್",
        "ವೈದ್ಯರನ್ನು ಭೇಟಿ",
    )
    if _has_any(text, lower, book_phrases):
        return NLUResult(intent=GeeniIntent.BOOK_APPOINTMENT, confidence=0.97, entities=entities)

    # 3. Doctor / slot availability vs general doctor discovery
    availability_phrases = (
        "available",
        "availability",
        "free slot",
        "slots",
        "can i consult",
        "उपलब्ध",
        "स्लॉट",
        "परामर्श",
        "ಲಭ್ಯ",
        "ಸ್ಲಾಟ್",
        "ಸಮಾಲೋಚಿಸ",
    )
    doctor_words = ("doctor", "doctors", "dr.", "dr ", "cardiologist", "physician", "डॉक्टर", "डॉ.", "चिकित्सक", "ವೈದ್ಯ", "ಡಾ.")

    if _has_any(text, lower, availability_phrases):
        if "time" in entities or "slot" in lower or ("doctor_name" in entities and ("time" in entities or "date" in entities)):
            return NLUResult(intent=GeeniIntent.CHECK_APPOINTMENT_AVAILABILITY, confidence=0.94, entities=entities)
        return NLUResult(intent=GeeniIntent.CHECK_DOCTOR_AVAILABILITY, confidence=0.93, entities=entities)

    find_doctor_phrases = (
        "find a doctor",
        "find doctors",
        "search doctor",
        "which doctors",
        "show doctors",
        "डॉक्टर खोजें",
        "डॉक्टर दिखाएं",
        "ವೈದ್ಯರನ್ನು ಹುಡುಕಿ",
        "ವೈದ್ಯರನ್ನು ತೋರಿಸಿ",
    )
    if _has_any(text, lower, find_doctor_phrases) or (
        ("specialty" in entities or "doctor_name" in entities)
        and workflow_state == BookingWorkflowState.IDLE
        and _has_any(text, lower, doctor_words)
    ):
        return NLUResult(intent=GeeniIntent.FIND_DOCTOR, confidence=0.90, entities=entities)

    # 4. In-flight booking state continuation (e.g., user answers "General physician.", "Tomorrow.", "11 AM.", "The first one.", "Yes, book it.")
    if workflow_state != BookingWorkflowState.IDLE:
        return NLUResult(
            intent=GeeniIntent.BOOK_APPOINTMENT,
            confidence=0.88,
            entities=entities,
            validation_notes=["Continuing active booking workflow state."],
        )

    # 5. Deterministic validation of optional LLM suggestion
    if llm_suggested_intent is not None and llm_suggested_intent != GeeniIntent.UNKNOWN:
        notes.append(f"Validated LLM suggestion: {llm_suggested_intent.value}")
        return NLUResult(intent=llm_suggested_intent, confidence=0.75, entities=entities, validation_notes=notes)

    return NLUResult(intent=GeeniIntent.GENERAL_GUIDANCE, confidence=0.60, entities=entities)
