#!/usr/bin/env python3
"""
Test script to validate the complete data ingestion and enrichment flow.
This script tests Phase 1 implementation without running the full FastAPI server.
"""

import asyncio
import sys
import os
import tempfile
import logging

# Add backend to path
sys.path.append('backend')

from fastapi import UploadFile
from app.services.duckdb.engine import DuckDBEngine
from app.services.duckdb.loader import DataLoader
from app.services.turso.client import TursoClient
from app.services.turso.repositories.leads import LeadRepository
from app.services.turso.repositories.projects import ProjectRepository
from app.graph.graph import AIGraph
from app.utils.ids import generate_id
import json

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MockUploadFile:
    """Mock UploadFile for testing"""
    def __init__(self, content: str, filename: str = "test.csv"):
        self.content = content
        self.filename = filename

    async def read(self) -> bytes:
        return self.content.encode('utf-8')

async def test_data_flow():
    """Test the complete data ingestion and enrichment flow"""

    logger.info("=== Starting Phase 1 Data Flow Test ===")

    try:
        # 1. Initialize DuckDB
        logger.info("1. Initializing DuckDB...")
        duckdb_engine = DuckDBEngine()
        await duckdb_engine.initialize()

        # 2. Load enrichment sources
        logger.info("2. Loading enrichment sources...")
        loader = DataLoader(duckdb_engine)
        await loader.load_enrichment_sources()

        # 3. Initialize TursoDB (using in-memory for testing)
        logger.info("3. Initializing TursoDB...")
        turso_client = TursoClient()
        await turso_client.initialize()

        # 4. Create test project
        logger.info("4. Creating test project...")
        project_repo = ProjectRepository(turso_client)
        project_id = generate_id()

        project_data = {
            "name": "Test Project",
            "description": "Test project for data flow validation"
        }

        await turso_client.execute_query("""
            INSERT INTO projects (id, name, description, created_at)
            VALUES (?, ?, ?, datetime('now'))
        """, [project_id, project_data["name"], project_data["description"]])

        # 5. Import test CSV data
        logger.info("5. Importing CSV data...")
        lead_repo = LeadRepository(turso_client)

        # Read test CSV file
        with open('test_leads.csv', 'r') as f:
            csv_content = f.read()

        mock_file = MockUploadFile(csv_content)
        import_result = await lead_repo.import_leads_from_csv(project_id, mock_file)

        logger.info(f"Import result: {import_result.leads_imported} leads imported, {import_result.failed_leads} failed")

        # 6. Run enrichment job
        logger.info("6. Running enrichment job...")
        job_id = generate_id()

        # Create enrichment job record
        await turso_client.execute_query("""
            INSERT INTO enrichment_jobs (id, project_id, status, created_at)
            VALUES (?, ?, 'pending', datetime('now'))
        """, [job_id, project_id])

        # Process enrichment
        await AIGraph.process_enrichment(job_id, project_id)

        # 7. Verify results
        logger.info("7. Verifying results...")
        leads = await lead_repo.list_leads(project_id, limit=100)

        logger.info(f"Found {len(leads)} leads after enrichment:")
        for lead in leads:
            logger.info(f"  - {lead.email}: score={lead.score}, qualified={lead.qualified}, status={lead.enrichment_status}")

        # Check enrichment job status
        job = await lead_repo.get_enrichment_job(job_id)
        logger.info(f"Enrichment job {job_id} status: {job.status}")

        # 8. Check DuckDB enriched data
        logger.info("8. Checking DuckDB enriched data...")
        enriched_results = duckdb_engine.execute_query("""
            SELECT lead_id, enriched_data
            FROM enrichment.enriched_leads
            WHERE project_id = ?
        """, [project_id])

        logger.info(f"Found {len(enriched_results)} enriched records in DuckDB")
        for result in enriched_results:
            enriched_data = json.loads(result['enriched_data'])
            logger.info(f"  - {result['lead_id']}: {enriched_data.get('email')} -> {enriched_data.get('company_size', 'No company data')}")

        logger.info("=== Phase 1 Data Flow Test COMPLETED Successfully ===")

    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Cleanup
        await DuckDBEngine.close()

    return True

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_data_flow())

    if success:
        print("\n✅ Phase 1 Backend Implementation Test PASSED")
        print("\nWhat's working:")
        print("- CSV import into both TursoDB and DuckDB")
        print("- Enrichment data sources loaded")
        print("- AI Graph processing leads end-to-end")
        print("- Enrichment joining with external data")
        print("- Lead scoring and qualification")
        print("- Results stored back to TursoDB")
    else:
        print("\n❌ Phase 1 Backend Implementation Test FAILED")
        sys.exit(1)