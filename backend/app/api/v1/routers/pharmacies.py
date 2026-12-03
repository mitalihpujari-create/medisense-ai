"""Pharmacy discovery, prescription review, and order lifecycle APIs."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_patient_profile,
    get_current_pharmacy_staff,
    get_current_user,
    require_roles,
)
from app.core.exceptions import AuthorizationError, NotFoundError
from app.db.session import get_db
from app.models.enums import PharmacyOrderStatus, UserRole
from app.models.patient import PatientProfile
from app.models.pharmacy import Pharmacy, PharmacyOrder, PharmacyStaff
from app.models.user import User
from app.schemas.pharmacy import (
    PharmacyCancelRequest,
    PharmacyOrderCreate,
    PharmacyOrderOut,
    PharmacyOut,
    PharmacyReviewRequest,
    PharmacyStatusUpdateRequest,
)
from app.services.pharmacy_service import (
    create_pharmacy_order,
    review_pharmacy_order,
    transition_pharmacy_order,
)

router = APIRouter(prefix="/pharmacies", tags=["Pharmacies"])


def _get_order_or_404(db: Session, order_id: str) -> PharmacyOrder:
    order = db.query(PharmacyOrder).filter(PharmacyOrder.id == order_id).first()
    if order is None:
        raise NotFoundError("Pharmacy order not found.")
    return order


@router.get("/", response_model=list[PharmacyOut])
def discover_pharmacies(
    city: str | None = None,
    postal_code: str | None = None,
    supports_pickup: bool | None = None,
    supports_delivery: bool | None = None,
    db: Session = Depends(get_db),
) -> list[PharmacyOut]:
    query = db.query(Pharmacy).filter(Pharmacy.is_active.is_(True))
    if city:
        query = query.filter(Pharmacy.city.ilike(f"%{city}%"))
    if supports_pickup is not None:
        query = query.filter(Pharmacy.supports_pickup.is_(supports_pickup))
    if supports_delivery is not None:
        query = query.filter(Pharmacy.supports_delivery.is_(supports_delivery))
    pharmacies = query.order_by(Pharmacy.name.asc()).all()
    if postal_code:
        pharmacies = [
            p for p in pharmacies if postal_code in (p.service_areas or []) or p.postal_code == postal_code
        ]
    return [PharmacyOut.model_validate(p) for p in pharmacies]


@router.post("/orders", response_model=PharmacyOrderOut, status_code=status.HTTP_201_CREATED)
def place_pharmacy_order(
    payload: PharmacyOrderCreate,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PharmacyOrderOut:
    order = create_pharmacy_order(db, patient=patient, payload=payload, actor_user_id=patient.user_id)
    return PharmacyOrderOut.model_validate(order)


@router.get("/orders/me", response_model=list[PharmacyOrderOut])
def list_my_pharmacy_orders(
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[PharmacyOrderOut]:
    orders = (
        db.query(PharmacyOrder)
        .filter(PharmacyOrder.patient_id == patient.id)
        .order_by(PharmacyOrder.created_at.desc())
        .all()
    )
    return [PharmacyOrderOut.model_validate(o) for o in orders]


@router.get("/staff/orders", response_model=list[PharmacyOrderOut])
def list_pharmacy_staff_orders(
    staff: PharmacyStaff = Depends(get_current_pharmacy_staff),
    db: Session = Depends(get_db),
) -> list[PharmacyOrderOut]:
    orders = (
        db.query(PharmacyOrder)
        .filter(PharmacyOrder.pharmacy_id == staff.pharmacy_id)
        .order_by(PharmacyOrder.created_at.desc())
        .all()
    )
    return [PharmacyOrderOut.model_validate(o) for o in orders]


@router.post("/staff/orders/{order_id}/review", response_model=PharmacyOrderOut)
def pharmacist_review_order(
    order_id: str,
    payload: PharmacyReviewRequest,
    staff: PharmacyStaff = Depends(get_current_pharmacy_staff),
    db: Session = Depends(get_db),
) -> PharmacyOrderOut:
    order = _get_order_or_404(db, order_id)
    if order.pharmacy_id != staff.pharmacy_id:
        raise AuthorizationError("Staff can only review orders belonging to their assigned pharmacy.")
    updated = review_pharmacy_order(
        db,
        order=order,
        approved=payload.approved,
        notes=payload.notes,
        rejection_reason=payload.rejection_reason,
        reviewer_user_id=staff.user_id,
    )
    return PharmacyOrderOut.model_validate(updated)


@router.patch("/staff/orders/{order_id}/status", response_model=PharmacyOrderOut)
def update_pharmacy_order_status(
    order_id: str,
    payload: PharmacyStatusUpdateRequest,
    staff: PharmacyStaff = Depends(get_current_pharmacy_staff),
    db: Session = Depends(get_db),
) -> PharmacyOrderOut:
    order = _get_order_or_404(db, order_id)
    if order.pharmacy_id != staff.pharmacy_id:
        raise AuthorizationError("Staff can only update orders belonging to their assigned pharmacy.")
    updated = transition_pharmacy_order(
        db,
        order=order,
        target_status=payload.status,
        notes=payload.notes,
        actor_user_id=staff.user_id,
    )
    return PharmacyOrderOut.model_validate(updated)


@router.get("/orders/{order_id}", response_model=PharmacyOrderOut)
def get_pharmacy_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PharmacyOrderOut:
    order = _get_order_or_404(db, order_id)
    if current_user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not pat or order.patient_id != pat.id:
            raise AuthorizationError("Cannot access another patient's pharmacy order.")
    elif current_user.role == UserRole.PHARMACY_STAFF.value:
        staff = db.query(PharmacyStaff).filter(PharmacyStaff.user_id == current_user.id).first()
        if not staff or order.pharmacy_id != staff.pharmacy_id:
            raise AuthorizationError("Cannot access orders from another pharmacy.")
    elif current_user.role != UserRole.ADMIN.value:
        raise AuthorizationError("Insufficient permissions to view this pharmacy order.")
    return PharmacyOrderOut.model_validate(order)


@router.post("/orders/{order_id}/cancel", response_model=PharmacyOrderOut)
def cancel_pharmacy_order(
    order_id: str,
    payload: PharmacyCancelRequest | None = None,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.PHARMACY_STAFF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PharmacyOrderOut:
    order = _get_order_or_404(db, order_id)
    if current_user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not pat or order.patient_id != pat.id:
            raise AuthorizationError("Cannot cancel another patient's pharmacy order.")
    elif current_user.role == UserRole.PHARMACY_STAFF.value:
        staff = db.query(PharmacyStaff).filter(PharmacyStaff.user_id == current_user.id).first()
        if not staff or order.pharmacy_id != staff.pharmacy_id:
            raise AuthorizationError("Cannot cancel orders for another pharmacy.")

    updated = transition_pharmacy_order(
        db,
        order=order,
        target_status=PharmacyOrderStatus.CANCELLED,
        notes=payload.reason if payload else "Cancelled",
        actor_user_id=current_user.id,
    )
    return PharmacyOrderOut.model_validate(updated)


@router.get("/{pharmacy_id}", response_model=PharmacyOut)
def get_pharmacy_details(pharmacy_id: str, db: Session = Depends(get_db)) -> PharmacyOut:
    pharmacy = db.query(Pharmacy).filter(Pharmacy.id == pharmacy_id, Pharmacy.is_active.is_(True)).first()
    if pharmacy is None:
        raise NotFoundError("Pharmacy not found.")
    return PharmacyOut.model_validate(pharmacy)
