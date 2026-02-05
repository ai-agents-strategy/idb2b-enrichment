from fastapi import APIRouter, Depends, BackgroundTasks
from app.schemas.enrichment import EnrichmentJobCreate, EnrichmentJobResponse
from app.services.turso.repositories.leads import LeadRepository
from app.graph.graph import AIGraph
from app.api.deps import get_turso_client

router = APIRouter()

@router.post("/run", response_model=EnrichmentJobResponse)
async def run_enrichment(
    enrichment_job: EnrichmentJobCreate,
    background_tasks: BackgroundTasks,
    turso_client = Depends(get_turso_client)
):
    repository = LeadRepository(turso_client)
    job = await repository.create_enrichment_job(enrichment_job)

    # Start enrichment process via AI Graph
    background_tasks.add_task(
        AIGraph.process_enrichment,
        job.job_id,
        enrichment_job.project_id
    )

    return job

@router.get("/{job_id}", response_model=EnrichmentJobResponse)
async def get_enrichment_job(
    job_id: str,
    turso_client = Depends(get_turso_client)
):
    repository = LeadRepository(turso_client)
    return await repository.get_enrichment_job(job_id)