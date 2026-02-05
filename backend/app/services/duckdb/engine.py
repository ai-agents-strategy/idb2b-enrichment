import duckdb
from typing import Optional, Dict, Any, List
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class DuckDBEngine:
    """
    DuckDB engine for ephemeral compute operations.
    Handles enrichment joins, scoring calculations, and analytics.
    """

    _instance: Optional['DuckDBEngine'] = None
    _connection: Optional[duckdb.DuckDBPyConnection] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DuckDBEngine, cls).__new__(cls)
        return cls._instance

    @classmethod
    async def initialize(cls):
        """Initialize DuckDB connection"""
        if cls._connection is None:
            logger.info("Initializing DuckDB connection")
            cls._connection = duckdb.connect(settings.duckdb_path)

            # Setup initial tables and extensions
            await cls._setup_database()

    @classmethod
    async def _setup_database(cls):
        """Setup DuckDB database with required extensions and tables"""
        try:
            # Install and load extensions
            cls._connection.execute("INSTALL httpfs")
            cls._connection.execute("LOAD httpfs")

            # Create base tables
            cls._connection.execute("""
                CREATE SCHEMA IF NOT EXISTS enrichment
            """)

            cls._connection.execute("""
                CREATE TABLE IF NOT EXISTS enrichment.raw_leads (
                    lead_id VARCHAR PRIMARY KEY,
                    project_id VARCHAR,
                    email VARCHAR,
                    first_name VARCHAR,
                    last_name VARCHAR,
                    company VARCHAR,
                    title VARCHAR,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)

            cls._connection.execute("""
                CREATE TABLE IF NOT EXISTS enrichment.enriched_leads (
                    lead_id VARCHAR PRIMARY KEY,
                    project_id VARCHAR,
                    enriched_data JSON,
                    enriched_at TIMESTAMP DEFAULT NOW()
                )
            """)

            logger.info("DuckDB database setup completed")

        except Exception as e:
            logger.error(f"Error setting up DuckDB database: {str(e)}")
            raise

    async def load_lead_data(self, lead_id: str, project_id: str) -> Dict[str, Any]:
        """Load raw lead data into DuckDB for processing"""
        try:
            logger.info(f"Loading lead data for {lead_id}")

            from app.services.turso.client import TursoClient
            from app.services.turso.repositories.leads import LeadRepository

            # Get lead data from TursoDB
            turso_client = TursoClient()
            await turso_client.initialize()
            repository = LeadRepository(turso_client)

            lead = await repository.get_lead(lead_id)

            # Insert into DuckDB for processing
            self._connection.execute("""
                INSERT OR REPLACE INTO enrichment.raw_leads
                (lead_id, project_id, email, first_name, last_name, company, title, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, NOW())
            """, [
                lead_id,
                project_id,
                lead.email or "",
                lead.first_name or "",
                lead.last_name or "",
                lead.company or "",
                lead.title or ""
            ])

            return {"lead_id": lead_id, "loaded": True}

        except Exception as e:
            logger.error(f"Error loading lead data: {str(e)}")
            raise

    def execute_query(self, query: str, params: Optional[List] = None) -> List[Dict[str, Any]]:
        """Execute a query and return results"""
        try:
            if params:
                result = self._connection.execute(query, params).fetchall()
            else:
                result = self._connection.execute(query).fetchall()

            # Convert to dict format
            columns = [desc[0] for desc in self._connection.description]
            return [dict(zip(columns, row)) for row in result]

        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            raise

    @classmethod
    async def close(cls):
        """Close DuckDB connection"""
        if cls._connection:
            cls._connection.close()
            cls._connection = None
            logger.info("DuckDB connection closed")