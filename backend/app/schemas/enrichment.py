from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

class EnrichmentJobCreate(BaseModel):
    project_id: str
    source_types: Optional[list[str]] = ["company_data", "email_validation"]

class EnrichmentJobResponse(BaseModel):
    job_id: str
    project_id: str
    status: str  # pending, running, completed, failed
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    leads_processed: Optional[int] = None
    leads_enriched: Optional[int] = None
    errors: Optional[list[str]] = None

    class Config:
        from_attributes = True

class EnrichmentResult(BaseModel):
    lead_id: str
    enriched_data: Dict[str, Any]
    score: Optional[float] = None
    qualified: Optional[bool] = None
    enrichment_status: str = "completed"

class EnrichmentSource(BaseModel):
    name: str
    type: str  # "api", "file", "database"
    config: Dict[str, Any]
    enabled: bool = True