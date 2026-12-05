"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.routers import (
    admin,
    appointments,
    auth,
    doctors,
    geeni,
    hospital_connect,
    hospitals,
    patients,
    payments,
    pharmacies,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(patients.router)
api_router.include_router(doctors.router)
api_router.include_router(hospitals.router)
api_router.include_router(appointments.router)
api_router.include_router(payments.router)
api_router.include_router(pharmacies.router)
api_router.include_router(hospital_connect.router)
api_router.include_router(admin.router)
api_router.include_router(geeni.router)
