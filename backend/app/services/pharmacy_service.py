"""Pharmacy order creation and state-machine lifecycle service."""

from datetime import datetime, timezone
import secrets

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.enums import FulfillmentType, NotificationType, PharmacyOrderStatus
from app.models.patient import MedicalReport, PatientProfile
from app.models.pharmacy import Pharmacy, PharmacyOrder, PharmacyOrderItem
from app.schemas.pharmacy import PharmacyOrderCreate
from app.services.audit_service import log_audit_event
from app.services.notification_service import dispatch_notification

VALID_PHARMACY_TRANSITIONS: dict[PharmacyOrderStatus, set[PharmacyOrderStatus]] = {
    PharmacyOrderStatus.REQUESTED: {
        PharmacyOrderStatus.AWAITING_PHARMACIST_REVIEW,
        PharmacyOrderStatus.CONFIRMED,
        PharmacyOrderStatus.CANCELLED,
        PharmacyOrderStatus.REJECTED,
    },
    PharmacyOrderStatus.AWAITING_PHARMACIST_REVIEW: {
        PharmacyOrderStatus.CONFIRMED,
        PharmacyOrderStatus.REJECTED,
        PharmacyOrderStatus.CANCELLED,
    },
    PharmacyOrderStatus.CONFIRMED: {
        PharmacyOrderStatus.PREPARING,
        PharmacyOrderStatus.CANCELLED,
    },
    PharmacyOrderStatus.PREPARING: {
        PharmacyOrderStatus.READY_FOR_PICKUP,
        PharmacyOrderStatus.OUT_FOR_DELIVERY,
        PharmacyOrderStatus.CANCELLED,
    },
    PharmacyOrderStatus.READY_FOR_PICKUP: {
        PharmacyOrderStatus.DELIVERED,
        PharmacyOrderStatus.CANCELLED,
    },
    PharmacyOrderStatus.OUT_FOR_DELIVERY: {
        PharmacyOrderStatus.DELIVERED,
    },
    PharmacyOrderStatus.DELIVERED: set(),
    PharmacyOrderStatus.CANCELLED: set(),
    PharmacyOrderStatus.REJECTED: set(),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_pharmacy_order(
    db: Session,
    *,
    patient: PatientProfile,
    payload: PharmacyOrderCreate,
    actor_user_id: str,
) -> PharmacyOrder:
    """Create a pharmacy order with fulfillment & service-area checks and initial review state."""
    pharmacy = db.query(Pharmacy).filter(Pharmacy.id == payload.pharmacy_id, Pharmacy.is_active.is_(True)).first()
    if pharmacy is None:
        raise NotFoundError("Pharmacy not found or inactive.")

    if payload.fulfillment_type == FulfillmentType.PICKUP and not pharmacy.supports_pickup:
        raise ValidationDomainError("Selected pharmacy does not support pickup.")
    if payload.fulfillment_type == FulfillmentType.DELIVERY:
        if not pharmacy.supports_delivery:
            raise ValidationDomainError("Selected pharmacy does not support delivery.")
        if not payload.delivery_address or not payload.delivery_postal_code:
            raise ValidationDomainError("Delivery address and postal code are required for delivery orders.")
        if pharmacy.service_areas and payload.delivery_postal_code not in pharmacy.service_areas:
            raise ValidationDomainError(
                f"Postal code '{payload.delivery_postal_code}' is outside this pharmacy's service area."
            )

    if payload.prescription_report_id:
        report = (
            db.query(MedicalReport)
            .filter(MedicalReport.id == payload.prescription_report_id, MedicalReport.patient_id == patient.id)
            .first()
        )
        if report is None:
            raise NotFoundError("Referenced prescription report not found for this patient.")

    initial_status = (
        PharmacyOrderStatus.AWAITING_PHARMACIST_REVIEW
        if payload.requires_pharmacist_review
        else PharmacyOrderStatus.REQUESTED
    )

    order = PharmacyOrder(
        reference_code=f"PHM-{secrets.token_hex(4).upper()}",
        patient_id=patient.id,
        pharmacy_id=pharmacy.id,
        prescription_report_id=payload.prescription_report_id,
        consultation_id=payload.consultation_id,
        fulfillment_type=payload.fulfillment_type.value,
        delivery_address=payload.delivery_address,
        delivery_postal_code=payload.delivery_postal_code,
        requires_pharmacist_review=payload.requires_pharmacist_review,
        status=initial_status.value,
        status_history=[
            {
                "status": initial_status.value,
                "timestamp": _now_iso(),
                "actor_user_id": actor_user_id,
                "notes": "Order created",
            }
        ],
    )
    db.add(order)
    db.flush()

    for item in payload.items:
        db.add(
            PharmacyOrderItem(
                order_id=order.id,
                medicine_name=item.medicine_name,
                dosage=item.dosage,
                quantity=item.quantity,
                instructions=item.instructions,
            )
        )

    dispatch_notification(
        db,
        user_id=patient.user_id,
        notification_type=NotificationType.PHARMACY_ORDER_UPDATE,
        title="Pharmacy Order Submitted",
        message=f"Order {order.reference_code} created with status {order.status}.",
        related_entity_type="pharmacy_order",
        related_entity_id=order.id,
    )
    log_audit_event(
        db,
        action="pharmacy_order.created",
        resource_type="pharmacy_order",
        resource_id=order.id,
        actor_user_id=actor_user_id,
        details={"status": order.status, "fulfillment_type": order.fulfillment_type},
    )
    db.commit()
    db.refresh(order)
    return order


def review_pharmacy_order(
    db: Session,
    *,
    order: PharmacyOrder,
    approved: bool,
    notes: str | None,
    rejection_reason: str | None,
    reviewer_user_id: str,
) -> PharmacyOrder:
    """Pharmacist approval or rejection step."""
    current = PharmacyOrderStatus(order.status)
    target = PharmacyOrderStatus.CONFIRMED if approved else PharmacyOrderStatus.REJECTED

    if target not in VALID_PHARMACY_TRANSITIONS.get(current, set()):
        raise ValidationDomainError(f"Order in status '{order.status}' cannot be reviewed into '{target.value}'.")
    if not approved and not rejection_reason:
        raise ValidationDomainError("A rejection reason is required when rejecting an order.")

    order.reviewed_by_user_id = reviewer_user_id
    order.reviewed_at = datetime.now(timezone.utc)
    order.review_notes = notes
    if not approved:
        order.rejection_reason = rejection_reason

    return transition_pharmacy_order(
        db,
        order=order,
        target_status=target,
        notes=notes or rejection_reason,
        actor_user_id=reviewer_user_id,
    )


def transition_pharmacy_order(
    db: Session,
    *,
    order: PharmacyOrder,
    target_status: PharmacyOrderStatus,
    notes: str | None,
    actor_user_id: str,
) -> PharmacyOrder:
    """Enforce state-machine transitions and fulfillment rules on pharmacy orders."""
    current = PharmacyOrderStatus(order.status)
    allowed = VALID_PHARMACY_TRANSITIONS.get(current, set())
    if target_status not in allowed:
        raise ValidationDomainError(
            f"Invalid pharmacy order transition from '{current.value}' to '{target_status.value}'."
        )

    if target_status == PharmacyOrderStatus.READY_FOR_PICKUP and order.fulfillment_type != FulfillmentType.PICKUP.value:
        raise ValidationDomainError("Delivery orders cannot transition to READY_FOR_PICKUP.")
    if target_status == PharmacyOrderStatus.OUT_FOR_DELIVERY and order.fulfillment_type != FulfillmentType.DELIVERY.value:
        raise ValidationDomainError("Pickup orders cannot transition to OUT_FOR_DELIVERY.")

    order.status = target_status.value
    if target_status == PharmacyOrderStatus.CANCELLED and notes:
        order.cancellation_reason = notes

    history = list(order.status_history or [])
    history.append(
        {
            "status": target_status.value,
            "timestamp": _now_iso(),
            "actor_user_id": actor_user_id,
            "notes": notes,
        }
    )
    order.status_history = history

    patient = db.query(PatientProfile).filter(PatientProfile.id == order.patient_id).first()
    if patient is not None:
        dispatch_notification(
            db,
            user_id=patient.user_id,
            notification_type=NotificationType.PHARMACY_ORDER_UPDATE,
            title="Pharmacy Order Updated",
            message=f"Order {order.reference_code} is now {target_status.value}.",
            related_entity_type="pharmacy_order",
            related_entity_id=order.id,
        )

    log_audit_event(
        db,
        action="pharmacy_order.status_updated",
        resource_type="pharmacy_order",
        resource_id=order.id,
        actor_user_id=actor_user_id,
        details={"from_status": current.value, "to_status": target_status.value},
    )
    db.commit()
    db.refresh(order)
    return order
