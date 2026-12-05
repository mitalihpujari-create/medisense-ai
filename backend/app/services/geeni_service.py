"""Geeni AI conversation manager, booking workflow state machine, and backend tool orchestrator."""

from datetime import datetime, time as dt_time, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.appointment import Appointment
from app.models.enums import AppointmentStatus, PaymentMode
from app.models.geeni import GeeniChatMessage, GeeniSession
from app.models.hospital import Department, DoctorAvailabilitySlot, DoctorProfile, Hospital
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.geeni import (
    BookingWorkflowState,
    GeeniChatRequest,
    GeeniChatResponse,
    GeeniIntent,
    GeeniMessageOut,
    GeeniSuggestedAction,
    SupportedLanguage,
)
from app.services.appointment_service import cancel_appointment, confirm_appointment, create_pending_appointment
from app.services.geeni_nlu import classify_and_validate_intent

_DISCLAIMERS: dict[SupportedLanguage, str] = {
    "en": "Geeni provides care navigation and verified appointment/doctor lookup, not a medical diagnosis.",
    "hi": "गीनी केवल देखभाल मार्गदर्शन और सत्यापित अपॉइंटमेंट/डॉक्टर जानकारी प्रदान करती है, चिकित्सीय निदान नहीं।",
    "kn": "ಗೀನಿ ಆರೈಕೆ ಮಾರ್ಗದರ್ಶನ ಮತ್ತು ದೃಢೀಕೃತ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್/ವೈದ್ಯರ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ನೀಡುತ್ತದೆ, ವೈದ್ಯಕೀಯ ರೋಗನಿರ್ಣಯವಲ್ಲ.",
}

_COPY: dict[str, dict[SupportedLanguage, str]] = {
    "ask_specialty_or_doctor": {
        "en": "Certainly. Would you like to choose a doctor or a medical specialty?",
        "hi": "ज़रूर। क्या आप किसी विशेष डॉक्टर या मेडिकल स्पेशलिटी का चयन करना चाहेंगे?",
        "kn": "ಖಂಡಿತ. ನೀವು ನಿರ್ದಿಷ್ಟ ವೈದ್ಯರನ್ನು ಅಥವಾ ವೈದ್ಯಕೀಯ ವಿಭಾಗವನ್ನು ಆಯ್ಕೆ ಮಾಡಲು ಬಯಸುತ್ತೀರಾ?",
    },
    "ask_date": {
        "en": "Which date would you prefer? (e.g., today, tomorrow, or YYYY-MM-DD)",
        "hi": "आप किस तारीख को अपॉइंटमेंट चाहते हैं? (जैसे आज, कल, या YYYY-MM-DD)",
        "kn": "ನೀವು ಯಾವ ದಿನಾಂಕವನ್ನು ಬಯಸುತ್ತೀರಿ? (ಉದಾ., ಇಂದು, ನಾಳೆ, ಅಥವಾ YYYY-MM-DD)",
    },
    "ask_time": {
        "en": "What time would work for you? (e.g., 11 AM)",
        "hi": "आपके लिए कौन सा समय उपयुक्त रहेगा? (जैसे सुबह 11 बजे)",
        "kn": "ನಿಮಗೆ ಯಾವ ಸಮಯ ಅನುಕೂಲಕರವಾಗಿದೆ? (ಉದಾ., ಬೆಳಿಗ್ಗೆ 11 ಗಂಟೆ)",
    },
    "booking_cancelled": {
        "en": "Your appointment booking draft has been cancelled. Let me know if you need anything else.",
        "hi": "आपकी अपॉइंटमेंट बुकिंग प्रक्रिया रद्द कर दी गई है। अगर आपको कुछ और चाहिए तो बताएं।",
        "kn": "ನಿಮ್ಮ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕಿಂಗ್ ಪ್ರಕ್ರಿಯೆಯನ್ನು ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ. ಬೇರೆ ಏನಾದರೂ ಸಹಾಯ ಬೇಕಿದ್ದರೆ ತಿಳಿಸಿ.",
    },
    "no_appointments": {
        "en": "You currently have no appointments on record.",
        "hi": "आपके नाम पर अभी कोई अपॉइंटमेंट दर्ज नहीं है।",
        "kn": "ನಿಮ್ಮ ಹೆಸರಿನಲ್ಲಿ ಪ್ರಸ್ತುತ ಯಾವುದೇ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು ದಾಖಲಾಗಿಲ್ಲ.",
    },
    "no_upcoming": {
        "en": "You have no upcoming appointments scheduled.",
        "hi": "आपका कोई आगामी अपॉइंटमेंट निर्धारित नहीं है।",
        "kn": "ನಿಮಗೆ ಯಾವುದೇ ಮುಂಬರುವ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ನಿಗದಿಯಾಗಿಲ್ಲ.",
    },
    "general": {
        "en": "I can help you check doctor availability, book or manage appointments, or find nearby hospitals. What would you like to do?",
        "hi": "मैं डॉक्टर की उपलब्धता जांचने, अपॉइंटमेंट बुक या प्रबंधित करने और नजदीकी अस्पताल खोजने में मदद कर सकती हूँ। आप क्या करना चाहेंगे?",
        "kn": "ವೈದ್ಯರ ಲಭ್ಯತೆ ಪರಿಶೀಲಿಸಲು, ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್ ಮಾಡಲು ಅಥವಾ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಗಳನ್ನು ಹುಡುಕಲು ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ನೀವು ಏನು ಮಾಡಲು ಬಯಸುತ್ತೀರಿ?",
    },
}


def _t(key: str, lang: SupportedLanguage) -> str:
    return _COPY[key].get(lang, _COPY[key]["en"])


def _get_or_create_patient_profile(db: Session, user: User) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        profile = PatientProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


def _get_or_create_session(
    db: Session,
    *,
    user: User,
    patient: PatientProfile,
    session_id: str | None,
    language: SupportedLanguage,
) -> GeeniSession:
    if session_id:
        existing = (
            db.query(GeeniSession)
            .filter(GeeniSession.id == session_id, GeeniSession.user_id == user.id)
            .first()
        )
        if existing is not None:
            existing.language = language
            return existing

    session = GeeniSession(
        user_id=user.id,
        patient_id=patient.id,
        language=language,
        workflow_state=BookingWorkflowState.IDLE.value,
        context_json={},
    )
    db.add(session)
    db.flush()
    return session


def _query_matching_doctors(
    db: Session,
    *,
    specialty: str | None = None,
    doctor_name: str | None = None,
    location: str | None = None,
) -> list[dict[str, Any]]:
    doctors = db.query(DoctorProfile).all()
    results: list[dict[str, Any]] = []
    for doc in doctors:
        user = db.query(User).filter(User.id == doc.user_id).first()
        hosp = db.query(Hospital).filter(Hospital.id == doc.hospital_id).first()
        dept = db.query(Department).filter(Department.id == doc.department_id).first() if doc.department_id else None
        full_name = user.full_name if user else "Doctor"

        if doctor_name:
            needle = doctor_name.lower().replace("dr.", "").replace("डॉ.", "").replace("ಡಾ.", "").strip()
            if needle and needle not in full_name.lower():
                continue
        if specialty:
            spec_l = specialty.lower()
            dept_name = (dept.name if dept else "").lower()
            if spec_l not in doc.specialization.lower() and spec_l not in dept_name:
                continue
        if location and hosp:
            loc_l = location.lower()
            if loc_l not in (hosp.city or "").lower() and loc_l not in (hosp.address or "").lower():
                continue

        results.append(
            {
                "doctor_id": doc.id,
                "doctor_name": full_name,
                "specialization": doc.specialization,
                "department_name": dept.name if dept else None,
                "hospital_id": doc.hospital_id,
                "hospital_name": hosp.name if hosp else "Hospital",
                "city": hosp.city if hosp else None,
                "consultation_fee": str(doc.consultation_fee),
                "is_verified": doc.is_verified,
            }
        )
    return results


def _query_available_slots(
    db: Session,
    *,
    doctor_ids: list[str] | None = None,
    date_str: str | None = None,
    time_str: str | None = None,
) -> list[dict[str, Any]]:
    query = db.query(DoctorAvailabilitySlot).filter(
        DoctorAvailabilitySlot.is_booked.is_(False),
        DoctorAvailabilitySlot.is_blocked.is_(False),
    )
    if doctor_ids is not None:
        if not doctor_ids:
            return []
        query = query.filter(DoctorAvailabilitySlot.doctor_id.in_(doctor_ids))

    slots = query.order_by(DoctorAvailabilitySlot.start_time.asc()).all()
    target_date = datetime.fromisoformat(date_str).date() if date_str else None
    target_minutes: int | None = None
    if time_str:
        hh, mm = map(int, time_str.split(":"))
        target_minutes = hh * 60 + mm

    matched: list[dict[str, Any]] = []
    for slot in slots:
        start_dt = slot.start_time
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=timezone.utc)
        if target_date and start_dt.date() != target_date:
            continue
        if target_minutes is not None:
            slot_minutes = start_dt.hour * 60 + start_dt.minute
            if abs(slot_minutes - target_minutes) > 60:
                continue

        doc = db.query(DoctorProfile).filter(DoctorProfile.id == slot.doctor_id).first()
        user = db.query(User).filter(User.id == doc.user_id).first() if doc else None
        hosp = db.query(Hospital).filter(Hospital.id == slot.hospital_id).first()
        matched.append(
            {
                "slot_id": slot.id,
                "doctor_id": slot.doctor_id,
                "doctor_name": user.full_name if user else "Doctor",
                "specialization": doc.specialization if doc else "",
                "hospital_id": slot.hospital_id,
                "hospital_name": hosp.name if hosp else "Hospital",
                "department_id": doc.department_id if doc else None,
                "start_time": start_dt.isoformat(),
                "end_time": slot.end_time.isoformat(),
                "date": start_dt.date().isoformat(),
                "time": start_dt.strftime("%H:%M"),
            }
        )
    return matched


def _handle_doctor_or_slot_query(
    db: Session,
    *,
    intent: GeeniIntent,
    entities: dict[str, Any],
    lang: SupportedLanguage,
) -> tuple[str, dict[str, Any], list[GeeniSuggestedAction]]:
    specialty = entities.get("specialty")
    doctor_name = entities.get("doctor_name")
    location = entities.get("location")
    date_str = entities.get("date")
    time_str = entities.get("time")

    doctors = _query_matching_doctors(db, specialty=specialty, doctor_name=doctor_name, location=location)
    if not doctors:
        if lang == "hi":
            reply = "क्षमा करें, आपके मानदंडों से मेल खाने वाला कोई सत्यापित डॉक्टर अभी उपलब्ध नहीं मिला।"
        elif lang == "kn":
            reply = "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಹುಡುಕಾಟಕ್ಕೆ ಹೊಂದುವ ಯಾವುದೇ ದೃಢೀಕೃತ ವೈದ್ಯರು ಕಂಡುಬಂದಿಲ್ಲ."
        else:
            reply = "I could not find any verified doctors matching those criteria in our system."
        return reply, {"availability_type": "no_matching_doctors", "doctors": [], "slots": []}, []

    doctor_ids = [d["doctor_id"] for d in doctors]
    slots = _query_available_slots(db, doctor_ids=doctor_ids, date_str=date_str, time_str=time_str)

    if intent == GeeniIntent.FIND_DOCTOR:
        names = ", ".join(f"{d['doctor_name']} ({d['specialization']} at {d['hospital_name']})" for d in doctors[:5])
        reply = f"Matching doctors found (general doctor discovery): {names}."
        return (
            reply,
            {"availability_type": "general_doctor_discovery", "doctors": doctors, "slots": slots},
            [GeeniSuggestedAction(label="Book an Appointment", prompt="Book an appointment")],
        )

    # Availability queries: clearly distinguish slot availability vs profile availability vs no open slots
    if not slots:
        doc_names = ", ".join(f"{d['doctor_name']} ({d['specialization']})" for d in doctors[:3])
        if date_str or time_str:
            if lang == "hi":
                reply = f"डॉक्टर प्रोफ़ाइल मिली ({doc_names}), लेकिन चुने गए समय/तारीख के लिए कोई खाली अपॉइंटमेंट स्लॉट उपलब्ध नहीं है।"
            elif lang == "kn":
                reply = f"ವೈದ್ಯರ ಪ್ರೊಫೈಲ್ ಲಭ್ಯವಿದೆ ({doc_names}), ಆದರೆ ಆಯ್ಕೆ ಮಾಡಿದ ದಿನಾಂಕ/ಸಮಯಕ್ಕೆ ಯಾವುದೇ ಖಾಲಿ ಸ್ಲಾಟ್‌ಗಳು ಲಭ್ಯವಿಲ್ಲ."
            else:
                reply = (
                    f"Doctor profile(s) found ({doc_names}), but there are currently no available appointment slots "
                    f"matching your requested date/time."
                )
        else:
            reply = (
                f"Doctor profile availability: {doc_names} are registered, but no open appointment slots "
                f"are currently published."
            )
        return (
            reply,
            {"availability_type": "no_available_slots", "doctors": doctors, "slots": []},
            [GeeniSuggestedAction(label="Check Another Date", prompt="Book an appointment")],
        )

    slot_lines = [
        f"{idx + 1}. {s['doctor_name']} ({s['specialization']}) at {s['hospital_name']} — {s['date']} at {s['time']}"
        for idx, s in enumerate(slots[:5])
    ]
    if intent == GeeniIntent.CHECK_APPOINTMENT_AVAILABILITY or date_str or time_str:
        avail_type = "appointment_slot_availability"
        header = "Available appointment slots returned by the appointment service:"
    else:
        avail_type = "doctor_profile_availability"
        header = "Available doctors with open appointment slots:"

    if lang == "hi":
        header = "उपलब्ध डॉक्टर और अपॉइंटमेंट स्लॉट:"
    elif lang == "kn":
        header = "ಲಭ್ಯವಿರುವ ವೈದ್ಯರು ಮತ್ತು ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಸ್ಲಾಟ್‌ಗಳು:"

    return (
        f"{header}\n" + "\n".join(slot_lines),
        {"availability_type": avail_type, "doctors": doctors, "slots": slots},
        [GeeniSuggestedAction(label="Book First Slot", prompt="Book an appointment")],
    )


def _handle_existing_appointments(
    db: Session,
    *,
    patient: PatientProfile,
    intent: GeeniIntent,
    session: GeeniSession,
    lang: SupportedLanguage,
) -> tuple[str, dict[str, Any]]:
    appts = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id)
        .order_by(Appointment.scheduled_start.asc())
        .all()
    )

    if intent == GeeniIntent.LIST_MY_APPOINTMENTS:
        if not appts:
            return _t("no_appointments", lang), {"appointments": []}
        lines = [
            f"- {a.reference_code}: {a.scheduled_start.isoformat()} ({a.status})"
            for a in appts
        ]
        header = (
            "आपके मौजूदा अपॉइंटमेंट:" if lang == "hi"
            else "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು:" if lang == "kn"
            else "Your existing appointments:"
        )
        return f"{header}\n" + "\n".join(lines), {
            "appointments": [{"id": a.id, "reference_code": a.reference_code, "status": a.status} for a in appts]
        }

    upcoming = [
        a for a in appts if a.status in {AppointmentStatus.PENDING.value, AppointmentStatus.CONFIRMED.value}
    ]

    if intent == GeeniIntent.GET_NEXT_APPOINTMENT:
        if not upcoming:
            return _t("no_upcoming", lang), {"next_appointment": None}
        nxt = upcoming[0]
        reply = (
            f"आपका अगला अपॉइंटमेंट {nxt.reference_code} ({nxt.scheduled_start.isoformat()}, स्थिति: {nxt.status}) है।"
            if lang == "hi"
            else f"ನಿಮ್ಮ ಮುಂದಿನ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ {nxt.reference_code} ({nxt.scheduled_start.isoformat()}, ಸ್ಥಿತಿ: {nxt.status}) ಆಗಿದೆ."
            if lang == "kn"
            else f"Your next appointment is {nxt.reference_code} on {nxt.scheduled_start.isoformat()} (status: {nxt.status})."
        )
        return reply, {"next_appointment": {"id": nxt.id, "reference_code": nxt.reference_code, "status": nxt.status}}

    if intent == GeeniIntent.CHECK_APPOINTMENT_STATUS:
        if not appts:
            return _t("no_appointments", lang), {"appointment": None}
        latest = upcoming[0] if upcoming else appts[-1]
        reply = (
            f"अपॉइंटमेंट {latest.reference_code} की वर्तमान स्थिति '{latest.status}' है।"
            if lang == "hi"
            else f"ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ {latest.reference_code} ಸ್ಥಿತಿ '{latest.status}' ಆಗಿದೆ."
            if lang == "kn"
            else f"Appointment {latest.reference_code} is currently '{latest.status}' (payment mode: {latest.payment_mode})."
        )
        return reply, {"appointment": {"id": latest.id, "reference_code": latest.reference_code, "status": latest.status}}

    if intent == GeeniIntent.CANCEL_APPOINTMENT:
        if not upcoming:
            return _t("no_upcoming", lang), {"cancelled": False}
        session.workflow_state = BookingWorkflowState.CANCELLING_APPOINTMENT.value
        target = upcoming[0]
        session.context_json = {"target_appointment_id": target.id, "target_reference": target.reference_code}
        reply = (
            f"क्या आप अपॉइंटमेंट {target.reference_code} ({target.scheduled_start.isoformat()}) को रद्द करना चाहते हैं? कृपया 'हाँ' लिखकर पुष्टि करें।"
            if lang == "hi"
            else f"ನೀವು ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ {target.reference_code} ({target.scheduled_start.isoformat()}) ಅನ್ನು ರದ್ದುಗೊಳಿಸಲು ಬಯಸುವಿರಾ? ದಯವಿಟ್ಟು 'ಹೌದು' ಎಂದು ದೃಢೀಕರಿಸಿ."
            if lang == "kn"
            else f"Would you like to cancel appointment {target.reference_code} on {target.scheduled_start.isoformat()}? Please reply 'yes' to confirm cancellation."
        )
        return reply, {"target_appointment_id": target.id, "reference_code": target.reference_code}

    if intent == GeeniIntent.RESCHEDULE_APPOINTMENT:
        if not upcoming:
            return _t("no_upcoming", lang), {"rescheduling": False}
        session.workflow_state = BookingWorkflowState.RESCHEDULING_APPOINTMENT.value
        target = upcoming[0]
        session.context_json = {"target_appointment_id": target.id, "target_reference": target.reference_code}
        reply = (
            f"अपॉइंटमेंट {target.reference_code} को रीशेड्यूल करने के लिए, कृपया नई तारीख और समय बताएं।"
            if lang == "hi"
            else f"ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ {target.reference_code} ಅನ್ನು ಮರುಹೊಂದಿಸಲು, ದಯವಿಟ್ಟು ಹೊಸ ದಿನಾಂಕ ಮತ್ತು ಸಮಯವನ್ನು ತಿಳಿಸಿ."
            if lang == "kn"
            else f"To reschedule appointment {target.reference_code}, please share your preferred new date and time."
        )
        return reply, {"target_appointment_id": target.id, "reference_code": target.reference_code}

    return _t("general", lang), {}


def _handle_booking_workflow(
    db: Session,
    *,
    patient: PatientProfile,
    session: GeeniSession,
    entities: dict[str, Any],
    lang: SupportedLanguage,
) -> tuple[str, dict[str, Any], list[GeeniSuggestedAction]]:
    ctx = dict(session.context_json or {})
    state = BookingWorkflowState(session.workflow_state)

    # Merge any newly extracted entities into booking context
    for key in ("specialty", "doctor_name", "date", "time", "location"):
        if key in entities and entities[key]:
            ctx[key] = entities[key]

    # Resolve doctor if doctor_name was supplied and not yet resolved
    if ctx.get("doctor_name") and not ctx.get("doctor_id"):
        matched_docs = _query_matching_doctors(db, doctor_name=ctx["doctor_name"])
        if matched_docs:
            ctx["doctor_id"] = matched_docs[0]["doctor_id"]
            ctx["doctor_name"] = matched_docs[0]["doctor_name"]
            ctx["specialty"] = ctx.get("specialty") or matched_docs[0]["specialization"]
            ctx["hospital_id"] = matched_docs[0]["hospital_id"]

    # Handle confirmation step
    if state == BookingWorkflowState.AWAITING_CONFIRMATION:
        if entities.get("confirmed") is True:
            selected = ctx.get("selected_slot")
            if not selected:
                session.workflow_state = BookingWorkflowState.BOOKING_FAILED.value
                session.context_json = ctx
                return "No slot is selected for booking. Please select a slot first.", {}, []

            session.workflow_state = BookingWorkflowState.BOOKING.value
            try:
                appt = create_pending_appointment(
                    db,
                    patient=patient,
                    hospital_id=selected["hospital_id"],
                    doctor_id=selected["doctor_id"],
                    department_id=selected.get("department_id"),
                    slot_id=selected["slot_id"],
                    payment_mode=PaymentMode.PAY_AT_HOSPITAL,
                    reason=ctx.get("reason") or f"Geeni booking ({ctx.get('specialty', 'Consultation')})",
                    actor_user_id=patient.user_id,
                )
                confirmed_appt = confirm_appointment(
                    db,
                    appointment=appt,
                    payment_mode_override=None,
                    actor_user_id=patient.user_id,
                )
                session.workflow_state = BookingWorkflowState.BOOKED.value
                ctx["booked_appointment_id"] = confirmed_appt.id
                ctx["booked_reference_code"] = confirmed_appt.reference_code
                session.context_json = ctx
                if lang == "hi":
                    reply = (
                        f"आपका अपॉइंटमेंट सफलतापूर्वक बुक और कन्फर्म हो गया है। संदर्भ कोड: {confirmed_appt.reference_code} "
                        f"({selected['doctor_name']}, {selected['date']} {selected['time']})."
                    )
                elif lang == "kn":
                    reply = (
                        f"ನಿಮ್ಮ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಯಶಸ್ವಿಯಾಗಿ ಬುಕ್ ಮತ್ತು ದೃಢೀಕರಿಸಲ್ಪಟ್ಟಿದೆ. ರೆಫರೆನ್ಸ್ ಕೋಡ್: {confirmed_appt.reference_code} "
                        f"({selected['doctor_name']}, {selected['date']} {selected['time']})."
                    )
                else:
                    reply = (
                        f"Your appointment has been booked and confirmed! Reference: {confirmed_appt.reference_code} "
                        f"with {selected['doctor_name']} on {selected['date']} at {selected['time']}."
                    )
                return (
                    reply,
                    {
                        "appointment_id": confirmed_appt.id,
                        "reference_code": confirmed_appt.reference_code,
                        "status": confirmed_appt.status,
                    },
                    [GeeniSuggestedAction(label="View My Appointments", route="/patient/appointments")],
                )
            except AppError as exc:
                session.workflow_state = BookingWorkflowState.BOOKING_FAILED.value
                session.context_json = ctx
                return f"Booking could not be completed: {exc.message}", {"error": exc.message}, []
        elif entities.get("confirmed") is False:
            session.workflow_state = BookingWorkflowState.IDLE.value
            session.context_json = {}
            return _t("booking_cancelled", lang), {}, []

    # Handle slot selection ("the first one", "1", etc.)
    if state == BookingWorkflowState.SELECTING_SLOT and "ordinal_index" in entities:
        candidates = ctx.get("candidate_slots", [])
        idx = int(entities["ordinal_index"])
        if 0 <= idx < len(candidates):
            chosen = candidates[idx]
            ctx["selected_slot"] = chosen
            session.workflow_state = BookingWorkflowState.AWAITING_CONFIRMATION.value
            session.context_json = ctx
            if lang == "hi":
                reply = (
                    f"कृपया पुष्टि करें: {chosen['doctor_name']} ({chosen['hospital_name']}), "
                    f"तारीख {chosen['date']}, समय {chosen['time']}। क्या मैं इसे बुक करूँ?"
                )
            elif lang == "kn":
                reply = (
                    f"ದಯವಿಟ್ಟು ದೃಢೀಕರಿಸಿ: {chosen['doctor_name']} ({chosen['hospital_name']}), "
                    f"ದಿನಾಂಕ {chosen['date']}, ಸಮಯ {chosen['time']}. ನಾನು ಇದನ್ನು ಬುಕ್ ಮಾಡಲೇ?"
                )
            else:
                reply = (
                    f"Please confirm the selected doctor, date, and time before I book it: "
                    f"{chosen['doctor_name']} at {chosen['hospital_name']} on {chosen['date']} at {chosen['time']}. "
                    f"Reply 'Yes, book it' to confirm."
                )
            return reply, {"selected_slot": chosen}, []
        return "That option number is out of range. Please pick one of the listed slot numbers.", {}, []

    # Collect missing booking fields in sequence
    if not ctx.get("specialty") and not ctx.get("doctor_id"):
        session.workflow_state = BookingWorkflowState.COLLECTING_SPECIALTY.value
        session.context_json = ctx
        return _t("ask_specialty_or_doctor", lang), {"context": ctx}, []

    if not ctx.get("date"):
        session.workflow_state = BookingWorkflowState.COLLECTING_DATE.value
        session.context_json = ctx
        return _t("ask_date", lang), {"context": ctx}, []

    if not ctx.get("time"):
        session.workflow_state = BookingWorkflowState.COLLECTING_TIME.value
        session.context_json = ctx
        return _t("ask_time", lang), {"context": ctx}, []

    # All required inputs present -> check actual backend availability slots
    session.workflow_state = BookingWorkflowState.CHECKING_AVAILABILITY.value
    doctors = _query_matching_doctors(
        db,
        specialty=ctx.get("specialty"),
        doctor_name=ctx.get("doctor_name"),
        location=ctx.get("location"),
    )
    doctor_ids = [ctx["doctor_id"]] if ctx.get("doctor_id") else [d["doctor_id"] for d in doctors]
    slots = _query_available_slots(db, doctor_ids=doctor_ids, date_str=ctx.get("date"), time_str=ctx.get("time"))

    if not slots:
        session.workflow_state = BookingWorkflowState.COLLECTING_TIME.value
        ctx.pop("time", None)
        session.context_json = ctx
        if lang == "hi":
            reply = "इस तारीख और समय के लिए कोई उपलब्ध स्लॉट नहीं मिला। कृपया कोई दूसरा समय बताएं।"
        elif lang == "kn":
            reply = "ಈ ದಿನಾಂಕ ಮತ್ತು ಸಮಯಕ್ಕೆ ಯಾವುದೇ ಲಭ್ಯವಿರುವ ಸ್ಲಾಟ್‌ಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಬೇರೆ ಸಮಯವನ್ನು ತಿಳಿಸಿ."
        else:
            reply = "I checked the appointment service and found no available slots for that date and time. Please suggest another time or date."
        return reply, {"slots": [], "context": ctx}, []

    ctx["candidate_slots"] = slots[:5]
    session.workflow_state = BookingWorkflowState.SELECTING_SLOT.value
    session.context_json = ctx
    slot_lines = [
        f"{i + 1}. {s['doctor_name']} ({s['specialization']}) — {s['date']} at {s['time']} ({s['hospital_name']})"
        for i, s in enumerate(ctx["candidate_slots"])
    ]
    if lang == "hi":
        header = "उपलब्ध अपॉइंटमेंट स्लॉट नीचे दिए गए हैं। आप कौन सा चुनेंगे?"
    elif lang == "kn":
        header = "ಲಭ್ಯವಿರುವ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಸ್ಲಾಟ್‌ಗಳು ಇಲ್ಲಿವೆ. ನೀವು ಯಾವುದನ್ನು ಆಯ್ಕೆ ಮಾಡುತ್ತೀರಿ?"
    else:
        header = "These are the available options returned by the appointment service. Which would you prefer?"
    return f"{header}\n" + "\n".join(slot_lines), {"slots": ctx["candidate_slots"], "context": ctx}, []


def process_geeni_message(
    db: Session,
    *,
    user: User,
    payload: GeeniChatRequest,
) -> GeeniChatResponse:
    """Process one conversational turn with NLU validation, state tracking, and real service calls."""
    patient = _get_or_create_patient_profile(db, user)
    session = _get_or_create_session(
        db,
        user=user,
        patient=patient,
        session_id=payload.session_id,
        language=payload.language,
    )
    current_state = BookingWorkflowState(session.workflow_state)

    # Record user message
    user_msg = GeeniChatMessage(
        session_id=session.id,
        role="user",
        content=payload.message,
        language=payload.language,
    )
    db.add(user_msg)

    nlu = classify_and_validate_intent(payload.message, workflow_state=current_state)
    intent = nlu.intent
    session.last_intent = intent.value

    suggested_actions: list[GeeniSuggestedAction] = []
    data: dict[str, Any] = {}

    # Handle active cancellation confirmation if in CANCELLING_APPOINTMENT
    if current_state == BookingWorkflowState.CANCELLING_APPOINTMENT and nlu.entities.get("confirmed") is True:
        target_id = (session.context_json or {}).get("target_appointment_id")
        appt = db.query(Appointment).filter(Appointment.id == target_id, Appointment.patient_id == patient.id).first()
        if appt is not None:
            cancelled = cancel_appointment(db, appointment=appt, reason="Cancelled via Geeni", actor_user_id=user.id)
            session.workflow_state = BookingWorkflowState.IDLE.value
            session.context_json = {}
            reply = f"Appointment {cancelled.reference_code} has been cancelled."
            data = {"cancelled_appointment_id": cancelled.id, "reference_code": cancelled.reference_code}
        else:
            session.workflow_state = BookingWorkflowState.IDLE.value
            session.context_json = {}
            reply = "Could not locate that appointment to cancel."
    elif intent == GeeniIntent.CANCEL_WORKFLOW:
        session.workflow_state = BookingWorkflowState.IDLE.value
        session.context_json = {}
        reply = _t("booking_cancelled", payload.language)
    elif intent in {
        GeeniIntent.FIND_DOCTOR,
        GeeniIntent.CHECK_DOCTOR_AVAILABILITY,
        GeeniIntent.CHECK_APPOINTMENT_AVAILABILITY,
    }:
        # Availability/discovery queries never transition into appointment history or overwrite booking unintentionally
        reply, data, suggested_actions = _handle_doctor_or_slot_query(
            db, intent=intent, entities=nlu.entities, lang=payload.language
        )
    elif intent in {
        GeeniIntent.LIST_MY_APPOINTMENTS,
        GeeniIntent.GET_NEXT_APPOINTMENT,
        GeeniIntent.CHECK_APPOINTMENT_STATUS,
        GeeniIntent.CANCEL_APPOINTMENT,
        GeeniIntent.RESCHEDULE_APPOINTMENT,
    }:
        reply, data = _handle_existing_appointments(
            db, patient=patient, intent=intent, session=session, lang=payload.language
        )
    elif intent == GeeniIntent.BOOK_APPOINTMENT:
        if current_state in {BookingWorkflowState.IDLE, BookingWorkflowState.BOOKED, BookingWorkflowState.BOOKING_FAILED}:
            session.workflow_state = BookingWorkflowState.COLLECTING_SPECIALTY.value
            session.context_json = {}
        reply, data, suggested_actions = _handle_booking_workflow(
            db, patient=patient, session=session, entities=nlu.entities, lang=payload.language
        )
    else:
        reply = _t("general", payload.language)
        suggested_actions = [
            GeeniSuggestedAction(label="Check Doctor Availability", prompt="Which doctors are available?"),
            GeeniSuggestedAction(label="Book an Appointment", prompt="Book an appointment"),
        ]

    assistant_msg = GeeniChatMessage(
        session_id=session.id,
        role="assistant",
        content=reply,
        language=payload.language,
        intent=intent.value,
        metadata_json={"workflow_state": session.workflow_state, "suggested_actions": [a.model_dump() for a in suggested_actions]},
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(session)

    return GeeniChatResponse(
        session_id=session.id,
        reply=reply,
        language=payload.language,
        intent=intent,
        workflow_state=BookingWorkflowState(session.workflow_state),
        extracted_entities=nlu.entities,
        data=data,
        suggested_actions=suggested_actions,
        disclaimer=_DISCLAIMERS.get(payload.language, _DISCLAIMERS["en"]),
    )


def get_geeni_history(db: Session, *, user: User, session_id: str | None = None) -> list[GeeniMessageOut]:
    """Retrieve persisted Geeni chat messages for the authenticated user."""
    query = db.query(GeeniSession).filter(GeeniSession.user_id == user.id)
    if session_id:
        session = query.filter(GeeniSession.id == session_id).first()
    else:
        session = query.order_by(GeeniSession.updated_at.desc()).first()

    if session is None:
        return []

    messages = (
        db.query(GeeniChatMessage)
        .filter(GeeniChatMessage.session_id == session.id)
        .order_by(GeeniChatMessage.created_at.asc())
        .all()
    )
    return [
        GeeniMessageOut(
            id=m.id,
            role=m.role,  # type: ignore[arg-type]
            content=m.content,
            language=m.language,  # type: ignore[arg-type]
            timestamp=m.created_at,
            intent=GeeniIntent(m.intent) if m.intent else None,
            suggested_actions=[
                GeeniSuggestedAction(**a) for a in (m.metadata_json or {}).get("suggested_actions", [])
            ],
        )
        for m in messages
    ]
