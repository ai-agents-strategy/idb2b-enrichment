from typing import List, Optional
from fastapi import UploadFile
from app.schemas.leads import LeadResponse, LeadImportResponse
from app.schemas.enrichment import EnrichmentJobCreate, EnrichmentJobResponse
from app.services.turso.client import TursoClient
from app.services.duckdb.engine import DuckDBEngine
from app.utils.ids import generate_id
import logging
import json
import csv
import io
import tempfile
import os

logger = logging.getLogger(__name__)

class LeadRepository:
    """
    Repository for lead data operations
    """

    def __init__(self, client: TursoClient):
        self.client = client

    async def import_leads_from_csv(self, project_id: str, file: UploadFile) -> LeadImportResponse:
        """Import leads from CSV file into both TursoDB and DuckDB"""
        try:
            content = await file.read()
            csv_text = content.decode('utf-8')
            csv_reader = csv.DictReader(io.StringIO(csv_text))

            # Create temporary file for DuckDB to read
            with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as temp_file:
                temp_file.write(csv_text)
                temp_csv_path = temp_file.name

            try:
                leads_imported = 0
                failed_leads = []
                lead_ids = []

                # Process CSV row by row for TursoDB
                csv_reader = csv.DictReader(io.StringIO(csv_text))
                for row in csv_reader:
                    try:
                        lead_id = generate_id()

                        # Extract lead data from CSV row
                        lead_data = {
                            "email": row.get("email", "").strip(),
                            "first_name": row.get("first_name", "").strip(),
                            "last_name": row.get("last_name", "").strip(),
                            "company": row.get("company", "").strip(),
                            "title": row.get("title", "").strip(),
                        }

                        # Basic validation
                        if not lead_data["email"]:
                            failed_leads.append({"row": row, "error": "Missing email"})
                            continue

                        # Insert lead into TursoDB
                        query = """
                            INSERT INTO leads (id, project_id, email, first_name, last_name, company, title, raw_data, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                        """

                        await self.client.execute_query(query, [
                            lead_id,
                            project_id,
                            lead_data["email"],
                            lead_data["first_name"],
                            lead_data["last_name"],
                            lead_data["company"],
                            lead_data["title"],
                            json.dumps(row)
                        ])

                        leads_imported += 1
                        lead_ids.append(lead_id)

                    except Exception as e:
                        failed_leads.append({"row": row, "error": str(e)})
                        continue

                # Load data into DuckDB for enrichment processing
                await self._load_into_duckdb(project_id, temp_csv_path, lead_ids)

                logger.info(f"Imported {leads_imported} leads for project {project_id}")

                return LeadImportResponse(
                    project_id=project_id,
                    leads_imported=leads_imported,
                    failed_leads=len(failed_leads),
                    errors=failed_leads[:10]  # Return first 10 errors
                )

            finally:
                # Clean up temporary file
                if os.path.exists(temp_csv_path):
                    os.unlink(temp_csv_path)

        except Exception as e:
            logger.error(f"Error importing leads: {str(e)}")
            raise

    async def _load_into_duckdb(self, project_id: str, csv_path: str, lead_ids: List[str]):
        """Load CSV data into DuckDB for enrichment processing"""
        try:
            duckdb_engine = DuckDBEngine()

            # Load CSV data into DuckDB with proper lead IDs
            query = f"""
                INSERT INTO enrichment.raw_leads
                SELECT
                    '{lead_ids[0]}' as lead_id,  -- We'll need to map these properly
                    '{project_id}' as project_id,
                    email,
                    first_name,
                    last_name,
                    company,
                    title,
                    NOW() as created_at
                FROM read_csv_auto('{csv_path}')
            """

            # For now, let's do a simpler approach - iterate through the data
            with open(csv_path, 'r') as f:
                csv_reader = csv.DictReader(f)
                for i, row in enumerate(csv_reader):
                    if i < len(lead_ids):  # Make sure we have a corresponding lead_id
                        insert_query = """
                            INSERT INTO enrichment.raw_leads
                            (lead_id, project_id, email, first_name, last_name, company, title, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, NOW())
                        """

                        duckdb_engine.execute_query(insert_query, [
                            lead_ids[i],
                            project_id,
                            row.get("email", "").strip(),
                            row.get("first_name", "").strip(),
                            row.get("last_name", "").strip(),
                            row.get("company", "").strip(),
                            row.get("title", "").strip()
                        ])

            logger.info(f"Loaded {len(lead_ids)} leads into DuckDB for project {project_id}")

        except Exception as e:
            logger.error(f"Error loading data into DuckDB: {str(e)}")
            # Don't fail the entire import if DuckDB fails
            pass

    async def get_lead(self, lead_id: str) -> LeadResponse:
        """Get lead by ID"""
        try:
            query = """
                SELECT
                    id,
                    project_id,
                    email,
                    first_name,
                    last_name,
                    company,
                    title,
                    score,
                    qualified,
                    enrichment_status,
                    outreach_status,
                    created_at,
                    updated_at
                FROM leads
                WHERE id = ?
            """

            result = await self.client.fetch_one(query, [lead_id])

            if not result:
                raise ValueError(f"Lead {lead_id} not found")

            return LeadResponse(**result)

        except Exception as e:
            logger.error(f"Error getting lead {lead_id}: {str(e)}")
            raise

    async def list_leads(self, project_id: str, limit: int = 100, offset: int = 0) -> List[LeadResponse]:
        """List leads for a project"""
        try:
            query = """
                SELECT
                    id,
                    project_id,
                    email,
                    first_name,
                    last_name,
                    company,
                    title,
                    score,
                    qualified,
                    enrichment_status,
                    outreach_status,
                    created_at,
                    updated_at
                FROM leads
                WHERE project_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """

            results = await self.client.fetch_all(query, [project_id, limit, offset])

            return [LeadResponse(**result) for result in results]

        except Exception as e:
            logger.error(f"Error listing leads for project {project_id}: {str(e)}")
            raise

    async def create_enrichment_job(self, job_request: EnrichmentJobCreate) -> EnrichmentJobResponse:
        """Create enrichment job"""
        try:
            job_id = generate_id()

            query = """
                INSERT INTO enrichment_jobs (id, project_id, status, created_at)
                VALUES (?, ?, 'pending', datetime('now'))
            """

            await self.client.execute_query(query, [
                job_id,
                job_request.project_id
            ])

            return EnrichmentJobResponse(
                job_id=job_id,
                project_id=job_request.project_id,
                status="pending",
                created_at=None  # Would be populated from DB
            )

        except Exception as e:
            logger.error(f"Error creating enrichment job: {str(e)}")
            raise

    async def get_enrichment_job(self, job_id: str) -> EnrichmentJobResponse:
        """Get enrichment job by ID"""
        try:
            query = """
                SELECT id, project_id, status, created_at, completed_at
                FROM enrichment_jobs
                WHERE id = ?
            """

            result = await self.client.fetch_one(query, [job_id])

            if not result:
                raise ValueError(f"Enrichment job {job_id} not found")

            return EnrichmentJobResponse(
                job_id=result["id"],
                project_id=result["project_id"],
                status=result["status"],
                created_at=result["created_at"],
                completed_at=result.get("completed_at")
            )

        except Exception as e:
            logger.error(f"Error getting enrichment job {job_id}: {str(e)}")
            raise

    async def update_lead_enrichment(self, lead_id: str, enriched_data: dict, score: float, qualified: bool):
        """Update lead with enrichment results"""
        try:
            query = """
                UPDATE leads
                SET
                    score = ?,
                    qualified = ?,
                    enrichment_status = 'completed',
                    updated_at = datetime('now')
                WHERE id = ?
            """

            await self.client.execute_query(query, [score, qualified, lead_id])

            # Store enrichment snapshot
            await self._create_lead_snapshot(lead_id, enriched_data, score)

        except Exception as e:
            logger.error(f"Error updating lead enrichment: {str(e)}")
            raise

    async def create_lead_snapshot(self, lead_id: str, snapshot_data: dict):
        """Create comprehensive lead snapshot with enhanced workflow data"""
        try:
            snapshot_id = generate_id()

            query = """
                INSERT INTO lead_snapshots (id, lead_id, enriched_data, score, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
            """

            await self.client.execute_query(query, [
                snapshot_id,
                lead_id,
                json.dumps(snapshot_data),
                snapshot_data.get("score", 0.0)
            ])

            logger.info(f"Created lead snapshot {snapshot_id} for lead {lead_id}")

        except Exception as e:
            logger.error(f"Error creating lead snapshot: {str(e)}")
            raise

    async def _create_lead_snapshot(self, lead_id: str, enriched_data: dict, score: float):
        """Create lead snapshot with enriched data (legacy method)"""
        try:
            snapshot_id = generate_id()

            query = """
                INSERT INTO lead_snapshots (id, lead_id, enriched_data, score, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
            """

            await self.client.execute_query(query, [
                snapshot_id,
                lead_id,
                json.dumps(enriched_data),
                score
            ])

        except Exception as e:
            logger.error(f"Error creating lead snapshot: {str(e)}")
            raise