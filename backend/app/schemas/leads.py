from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime

class LeadResponse(BaseModel):
    id: str
    project_id: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None
    score: Optional[float] = None
    qualified: Optional[bool] = None
    enrichment_status: Optional[str] = "pending"
    outreach_status: Optional[str] = "not_sent"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class LeadImportResponse(BaseModel):
    project_id: str
    leads_imported: int
    failed_leads: int
    errors: List[Dict[str, Any]] = []

class LeadCreate(BaseModel):
    project_id: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None

class LeadUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None
    score: Optional[float] = None
    qualified: Optional[bool] = None
    enrichment_status: Optional[str] = None
    outreach_status: Optional[str] = None

class LeadBulkAction(BaseModel):
    lead_ids: List[str]
    action: str  # "enrich", "send_outreach", "qualify"