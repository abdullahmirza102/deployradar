from fastapi import APIRouter

from app.api.routers.dashboard import router as dashboard_router
from app.api.routers.deployments import router as deployments_router
from app.api.routers.incidents import router as incidents_router
from app.api.routers.services import router as services_router
from app.api.routers.webhooks import router as webhooks_router
from app.api.routers.ws import router as ws_router

api_router = APIRouter()
api_router.include_router(services_router, prefix="/services", tags=["services"])
api_router.include_router(deployments_router, prefix="/deployments", tags=["deployments"])
api_router.include_router(webhooks_router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(incidents_router, prefix="/incidents", tags=["incidents"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(ws_router, prefix="/ws", tags=["ws"])
