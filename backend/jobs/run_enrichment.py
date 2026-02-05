#!/usr/bin/env python3

import asyncio
import sys
import logging
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph.graph import AIGraph
from app.core.logging import setup_logging
from app.services.turso.client import TursoClient
from app.services.duckdb.engine import DuckDBEngine

logger = setup_logging()

async def run_enrichment_job(job_id: str, project_id: str):
    """Run enrichment job"""
    try:
        logger.info(f"Starting enrichment job {job_id} for project {project_id}")

        # Initialize services
        await TursoClient.initialize()
        await DuckDBEngine.initialize()

        # Run enrichment via AI Graph
        await AIGraph.process_enrichment(job_id, project_id)

        logger.info(f"Completed enrichment job {job_id}")

    except Exception as e:
        logger.error(f"Error in enrichment job {job_id}: {str(e)}")
        raise

    finally:
        # Cleanup
        await TursoClient.close()
        await DuckDBEngine.close()

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python run_enrichment.py <job_id> <project_id>")
        sys.exit(1)

    job_id = sys.argv[1]
    project_id = sys.argv[2]

    asyncio.run(run_enrichment_job(job_id, project_id))