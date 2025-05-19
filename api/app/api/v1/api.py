from fastapi import APIRouter

from app.api.v1.endpoints import leases, clickup, document, renewals, emails

api_router = APIRouter()
api_router.include_router(leases.router, prefix="/leases", tags=["leases"])
api_router.include_router(clickup.router, prefix="/clickup", tags=["clickup"])
api_router.include_router(document.router, prefix="/document", tags=["document"])
api_router.include_router(renewals.router, prefix="/renewals", tags=["renewals"])
api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
