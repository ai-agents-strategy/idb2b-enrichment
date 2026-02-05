from fastapi import APIRouter, Depends
from typing import List
from app.schemas.projects import ProjectCreate, ProjectResponse
from app.services.turso.repositories.projects import ProjectRepository
from app.api.deps import get_turso_client

router = APIRouter()

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    turso_client = Depends(get_turso_client)
):
    repository = ProjectRepository(turso_client)
    return await repository.create_project(project)

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    turso_client = Depends(get_turso_client)
):
    repository = ProjectRepository(turso_client)
    return await repository.list_projects()

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    turso_client = Depends(get_turso_client)
):
    repository = ProjectRepository(turso_client)
    return await repository.get_project(project_id)