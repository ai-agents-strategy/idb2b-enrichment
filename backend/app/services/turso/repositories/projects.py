from typing import List, Optional
from app.schemas.projects import ProjectCreate, ProjectResponse
from app.services.turso.client import TursoClient
from app.utils.ids import generate_id
import logging

logger = logging.getLogger(__name__)

class ProjectRepository:
    """
    Repository for project data operations
    """

    def __init__(self, client: TursoClient):
        self.client = client

    async def create_project(self, project: ProjectCreate) -> ProjectResponse:
        """Create a new project"""
        try:
            project_id = generate_id()

            query = """
                INSERT INTO projects (id, name, description, created_by, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
            """

            await self.client.execute_query(query, [
                project_id,
                project.name,
                project.description,
                project.created_by
            ])

            # Fetch created project
            created_project = await self.get_project(project_id)
            logger.info(f"Created project {project_id}")

            return created_project

        except Exception as e:
            logger.error(f"Error creating project: {str(e)}")
            raise

    async def get_project(self, project_id: str) -> ProjectResponse:
        """Get project by ID"""
        try:
            query = """
                SELECT id, name, description, created_by, created_at, updated_at
                FROM projects
                WHERE id = ?
            """

            result = await self.client.fetch_one(query, [project_id])

            if not result:
                raise ValueError(f"Project {project_id} not found")

            return ProjectResponse(**result)

        except Exception as e:
            logger.error(f"Error getting project {project_id}: {str(e)}")
            raise

    async def list_projects(self, created_by: Optional[str] = None) -> List[ProjectResponse]:
        """List all projects"""
        try:
            if created_by:
                query = """
                    SELECT id, name, description, created_by, created_at, updated_at
                    FROM projects
                    WHERE created_by = ?
                    ORDER BY created_at DESC
                """
                results = await self.client.fetch_all(query, [created_by])
            else:
                query = """
                    SELECT id, name, description, created_by, created_at, updated_at
                    FROM projects
                    ORDER BY created_at DESC
                """
                results = await self.client.fetch_all(query)

            return [ProjectResponse(**result) for result in results]

        except Exception as e:
            logger.error(f"Error listing projects: {str(e)}")
            raise

    async def update_project(self, project_id: str, updates: dict) -> ProjectResponse:
        """Update project"""
        try:
            set_clauses = []
            params = []

            for key, value in updates.items():
                if key in ['name', 'description']:
                    set_clauses.append(f"{key} = ?")
                    params.append(value)

            if not set_clauses:
                raise ValueError("No valid fields to update")

            set_clauses.append("updated_at = datetime('now')")
            params.append(project_id)

            query = f"""
                UPDATE projects
                SET {', '.join(set_clauses)}
                WHERE id = ?
            """

            await self.client.execute_query(query, params)

            return await self.get_project(project_id)

        except Exception as e:
            logger.error(f"Error updating project {project_id}: {str(e)}")
            raise

    async def delete_project(self, project_id: str) -> bool:
        """Delete project"""
        try:
            query = "DELETE FROM projects WHERE id = ?"
            await self.client.execute_query(query, [project_id])

            logger.info(f"Deleted project {project_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting project {project_id}: {str(e)}")
            raise