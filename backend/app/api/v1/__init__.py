"""Combined API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    access_requests,
    accounts,
    airlock,
    analysis,
    audit,
    auth,
    datasets,
    health,
    projects,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(accounts.router)
api_router.include_router(datasets.router)
api_router.include_router(projects.router)
api_router.include_router(access_requests.router)
api_router.include_router(analysis.router)
api_router.include_router(airlock.router)
api_router.include_router(audit.router)
