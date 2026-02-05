from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.logging import setup_logging
from app.services.duckdb.engine import DuckDBEngine
from app.services.turso.client import TursoClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger = setup_logging()
    logger.info("Starting AI Lead Qualification Platform")

    # Initialize database connections
    await TursoClient.initialize()
    await DuckDBEngine.initialize()

    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Shutting down application")
    await DuckDBEngine.close()
    await TursoClient.close()
    logger.info("Application shutdown complete")