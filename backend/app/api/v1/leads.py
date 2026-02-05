from fastapi import APIRouter, Depends, File, UploadFile
from typing import List, Optional
from app.schemas.leads import LeadResponse, LeadImportResponse
from app.services.turso.repositories.leads import LeadRepository
from app.api.deps import get_turso_client

router = APIRouter()

@router.post("/import", response_model=LeadImportResponse)
async def import_leads(
    project_id: str,
    file: UploadFile = File(...),
    turso_client = Depends(get_turso_client)
):
    repository = LeadRepository(turso_client)
    return await repository.import_leads_from_csv(project_id, file)

@router.get("/", response_model=List[LeadResponse])
async def list_leads(
    project_id: str,
    limit: Optional[int] = 100,
    offset: Optional[int] = 0,
    turso_client = Depends(get_turso_client)
):
    repository = LeadRepository(turso_client)
    return await repository.list_leads(project_id, limit, offset)

@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: str,
    turso_client = Depends(get_turso_client)
):
    repository = LeadRepository(turso_client)
    return await repository.get_lead(lead_id)