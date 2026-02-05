from fastapi import APIRouter
from .projects import router as projects_router
from .leads import router as leads_router
from .enrichment import router as enrichment_router
from .outreach import router as outreach_router
from .webhooks import router as webhooks_router

api_router = APIRouter()

api_router.include_router(projects_router, prefix="/projects", tags=["projects"])
api_router.include_router(leads_router, prefix="/leads", tags=["leads"])
api_router.include_router(enrichment_router, prefix="/enrichment", tags=["enrichment"])
api_router.include_router(outreach_router, prefix="/outreach", tags=["outreach"])
api_router.include_router(webhooks_router, prefix="/webhooks", tags=["webhooks"])