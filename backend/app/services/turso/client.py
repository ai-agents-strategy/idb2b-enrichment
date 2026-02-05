import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class TursoClient:
    """
    TursoDB client for persistent state management
    """

    _instance: Optional['TursoClient'] = None
    _session: Optional[aiohttp.ClientSession] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TursoClient, cls).__new__(cls)
        return cls._instance

    @classmethod
    async def initialize(cls):
        """Initialize TursoDB client"""
        if cls._session is None:
            logger.info("Initializing TursoDB client")
            cls._session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {settings.turso_auth_token}",
                    "Content-Type": "application/json"
                }
            )

            # Initialize database schema
            await cls._initialize_schema()

    @classmethod
    async def _initialize_schema(cls):
        """Initialize database schema"""
        try:
            logger.info("Initializing TursoDB schema")

            # This would typically run migration SQL
            # For now, we'll assume the schema is already set up

            logger.info("TursoDB schema initialized")

        except Exception as e:
            logger.error(f"Error initializing TursoDB schema: {str(e)}")
            raise

    async def execute_query(self, query: str, params: Optional[List] = None) -> Dict[str, Any]:
        """Execute SQL query against TursoDB"""
        try:
            payload = {
                "statements": [{
                    "q": query,
                    "params": params or []
                }]
            }

            async with self._session.post(settings.turso_database_url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"TursoDB query failed: {error_text}")

                result = await response.json()
                return result

        except Exception as e:
            logger.error(f"Error executing TursoDB query: {str(e)}")
            raise

    async def fetch_one(self, query: str, params: Optional[List] = None) -> Optional[Dict[str, Any]]:
        """Fetch single row"""
        result = await self.execute_query(query, params)
        rows = result.get("results", [{}])[0].get("rows", [])
        columns = result.get("results", [{}])[0].get("columns", [])

        if not rows:
            return None

        return dict(zip(columns, rows[0]))

    async def fetch_all(self, query: str, params: Optional[List] = None) -> List[Dict[str, Any]]:
        """Fetch all rows"""
        result = await self.execute_query(query, params)
        rows = result.get("results", [{}])[0].get("rows", [])
        columns = result.get("results", [{}])[0].get("columns", [])

        return [dict(zip(columns, row)) for row in rows]

    @classmethod
    async def close(cls):
        """Close TursoDB client"""
        if cls._session:
            await cls._session.close()
            cls._session = None
            logger.info("TursoDB client closed")