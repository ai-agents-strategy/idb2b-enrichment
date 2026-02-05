from typing import Generator
from app.services.turso.client import TursoClient
from app.services.duckdb.engine import DuckDBEngine

async def get_turso_client() -> TursoClient:
    return TursoClient()

async def get_duckdb_engine() -> DuckDBEngine:
    return DuckDBEngine()