from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.lifecycle import lifespan
from app.api.v1.router import api_router
from app.core.config import settings

app = FastAPI(
    title="AI Lead Qualification Platform",
    description="AI-first lead intelligence system for enrichment and qualification",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}