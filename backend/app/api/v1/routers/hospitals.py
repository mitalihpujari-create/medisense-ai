"""Hospital, department, doctor discovery, geolocation search, emergency, and directions APIs."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.session import get_db
from app.models.hospital import Department, DoctorAvailabilitySlot, DoctorProfile, Hospital
from app.models.user import User
from app.schemas.hospital import (
    DepartmentOut,
    DirectionsResponse,
    DoctorAvailabilityOut,
    DoctorDiscoveryOut,
    ExternalFacilityOut,
    HospitalOut,
    NearbySearchResponse,
)
from app.services.location_service import (
    build_directions_links,
    geocode_location,
    haversine_km,
    search_external_medical_facilities,
)

router = APIRouter(prefix="/hospitals", tags=["Hospitals & Locations"])


def _hospital_to_out(hospital: Hospital, distance_km: float | None = None) -> HospitalOut:
    data = HospitalOut.model_validate(hospital).model_dump()
    data["distance_km"] = distance_km
    return HospitalOut(**data)


@router.get("/", response_model=list[HospitalOut])
def list_hospitals(
    city: str | None = None,
    q: str | None = None,
    emergency_services: bool | None = None,
    db: Session = Depends(get_db),
) -> list[HospitalOut]:
    query = db.query(Hospital).filter(Hospital.is_active.is_(True))
    if city:
        query = query.filter(Hospital.city.ilike(f"%{city}%"))
    if q:
        query = query.filter(Hospital.name.ilike(f"%{q}%"))
    if emergency_services is not None:
        query = query.filter(Hospital.emergency_services.is_(emergency_services))
    return [_hospital_to_out(h) for h in query.order_by(Hospital.name.asc()).all()]


@router.get("/nearby", response_model=NearbySearchResponse)
async def search_nearby_hospitals(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location: str | None = Query(default=None, min_length=2, max_length=200),
    radius_km: float = Query(default=10.0, gt=0.5, le=100.0),
    emergency_only: bool = False,
    include_external: bool = True,
    db: Session = Depends(get_db),
) -> NearbySearchResponse:
    """Search nearby registered hospitals and genuine external map facilities."""
    if lat is None or lon is None:
        if not location:
            raise ValidationDomainError("Provide either browser coordinates (lat, lon) or a manual location string.")
        lat, lon, _ = await geocode_location(location)

    query = db.query(Hospital).filter(Hospital.is_active.is_(True))
    if emergency_only:
        query = query.filter(Hospital.emergency_services.is_(True))

    registered: list[HospitalOut] = []
    for hosp in query.all():
        if hosp.latitude is not None and hosp.longitude is not None:
            dist = haversine_km(lat, lon, hosp.latitude, hosp.longitude)
            if dist <= radius_km:
                registered.append(_hospital_to_out(hosp, distance_km=dist))
    registered.sort(key=lambda h: h.distance_km if h.distance_km is not None else 9999.0)

    external_items: list[ExternalFacilityOut] = []
    provider_name: str | None = None
    warnings: list[str] = []
    if include_external:
        raw_ext, provider_name, warnings = await search_external_medical_facilities(
            latitude=lat,
            longitude=lon,
            radius_km=radius_km,
            emergency_only=emergency_only,
        )
        external_items = [ExternalFacilityOut(**item) for item in raw_ext]

    return NearbySearchResponse(
        query_latitude=lat,
        query_longitude=lon,
        radius_km=radius_km,
        registered_hospitals=registered,
        external_facilities=external_items,
        external_provider=provider_name,
        provider_warnings=warnings,
    )


@router.get("/emergency", response_model=NearbySearchResponse)
async def discover_emergency_facilities(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
    location: str | None = Query(default=None, min_length=2, max_length=200),
    radius_km: float = Query(default=15.0, gt=0.5, le=100.0),
    include_external: bool = True,
    db: Session = Depends(get_db),
) -> NearbySearchResponse:
    return await search_nearby_hospitals(
        lat=lat,
        lon=lon,
        location=location,
        radius_km=radius_km,
        emergency_only=True,
        include_external=include_external,
        db=db,
    )


@router.get("/doctors", response_model=list[DoctorDiscoveryOut])
def discover_doctors(
    hospital_id: str | None = None,
    department_id: str | None = None,
    specialization: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
) -> list[DoctorDiscoveryOut]:
    query = db.query(DoctorProfile)
    if hospital_id:
        query = query.filter(DoctorProfile.hospital_id == hospital_id)
    if department_id:
        query = query.filter(DoctorProfile.department_id == department_id)
    if specialization:
        query = query.filter(DoctorProfile.specialization.ilike(f"%{specialization}%"))

    results: list[DoctorDiscoveryOut] = []
    for doc in query.all():
        user = db.query(User).filter(User.id == doc.user_id).first()
        if q and user and q.lower() not in user.full_name.lower() and q.lower() not in doc.specialization.lower():
            continue
        hospital = db.query(Hospital).filter(Hospital.id == doc.hospital_id).first()
        dept = db.query(Department).filter(Department.id == doc.department_id).first() if doc.department_id else None
        results.append(
            DoctorDiscoveryOut(
                id=doc.id,
                user_id=doc.user_id,
                full_name=user.full_name if user else "Doctor",
                hospital_id=doc.hospital_id,
                hospital_name=hospital.name if hospital else None,
                department_id=doc.department_id,
                department_name=dept.name if dept else None,
                specialization=doc.specialization,
                registration_number=doc.registration_number,
                qualification=doc.qualification,
                experience_years=doc.experience_years,
                consultation_fee=doc.consultation_fee,
                bio=doc.bio,
                is_verified=doc.is_verified,
            )
        )
    return results


@router.get("/{hospital_id}", response_model=HospitalOut)
def get_hospital_details(hospital_id: str, db: Session = Depends(get_db)) -> HospitalOut:
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id, Hospital.is_active.is_(True)).first()
    if hospital is None:
        raise NotFoundError("Hospital not found.")
    return _hospital_to_out(hospital)


@router.get("/{hospital_id}/departments", response_model=list[DepartmentOut])
def list_hospital_departments(hospital_id: str, db: Session = Depends(get_db)) -> list[DepartmentOut]:
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if hospital is None:
        raise NotFoundError("Hospital not found.")
    depts = (
        db.query(Department)
        .filter(Department.hospital_id == hospital_id, Department.is_active.is_(True))
        .order_by(Department.name.asc())
        .all()
    )
    return [DepartmentOut.model_validate(d) for d in depts]


@router.get("/{hospital_id}/doctors/{doctor_id}/availability", response_model=list[DoctorAvailabilityOut])
def get_doctor_availability(
    hospital_id: str,
    doctor_id: str,
    only_available: bool = True,
    db: Session = Depends(get_db),
) -> list[DoctorAvailabilityOut]:
    doctor = (
        db.query(DoctorProfile)
        .filter(DoctorProfile.id == doctor_id, DoctorProfile.hospital_id == hospital_id)
        .first()
    )
    if doctor is None:
        raise NotFoundError("Doctor not found at this hospital.")

    query = db.query(DoctorAvailabilitySlot).filter(DoctorAvailabilitySlot.doctor_id == doctor.id)
    if only_available:
        query = query.filter(
            DoctorAvailabilitySlot.is_booked.is_(False),
            DoctorAvailabilitySlot.is_blocked.is_(False),
        )
    slots = query.order_by(DoctorAvailabilitySlot.start_time.asc()).all()
    return [DoctorAvailabilityOut.model_validate(s) for s in slots]


@router.get("/{hospital_id}/directions", response_model=DirectionsResponse)
def get_hospital_directions(
    hospital_id: str,
    origin_lat: float | None = Query(default=None, ge=-90, le=90),
    origin_lon: float | None = Query(default=None, ge=-180, le=180),
    db: Session = Depends(get_db),
) -> DirectionsResponse:
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if hospital is None:
        raise NotFoundError("Hospital not found.")
    if hospital.latitude is None or hospital.longitude is None:
        raise ValidationDomainError("Hospital does not have verified coordinates on file.")

    osm_url, gmaps_url = build_directions_links(
        dest_lat=hospital.latitude,
        dest_lon=hospital.longitude,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
    )
    dist = (
        haversine_km(origin_lat, origin_lon, hospital.latitude, hospital.longitude)
        if origin_lat is not None and origin_lon is not None
        else None
    )
    return DirectionsResponse(
        hospital_id=hospital.id,
        hospital_name=hospital.name,
        destination_latitude=hospital.latitude,
        destination_longitude=hospital.longitude,
        origin_latitude=origin_lat,
        origin_lon=origin_lon,
        openstreetmap_directions_url=osm_url,
        google_maps_directions_url=gmaps_url,
        estimated_straight_line_km=dist,
    )
