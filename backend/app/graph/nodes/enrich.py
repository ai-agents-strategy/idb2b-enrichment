from ..state import LeadGraphState, EnrichmentStatus
from app.services.duckdb.engine import DuckDBEngine
from app.services.duckdb.joins import EnrichmentJoiner
import logging

logger = logging.getLogger(__name__)

async def enrich_lead(state: LeadGraphState) -> LeadGraphState:
    """
    Enrich lead data by joining with external data sources via DuckDB
    """
    try:
        logger.info(f"Enriching lead {state.lead_id}")

        state.enrichment_status = EnrichmentStatus.IN_PROGRESS

        # Get DuckDB engine
        duckdb_engine = DuckDBEngine()

        # Load raw lead data into DuckDB
        await duckdb_engine.load_lead_data(state.lead_id, state.project_id)

        # Perform enrichment joins
        joiner = EnrichmentJoiner(duckdb_engine)
        enriched_data = await joiner.enrich_lead(state.lead_id)

        state.enriched_data = enriched_data
        state.enrichment_status = EnrichmentStatus.COMPLETED

        logger.info(f"Successfully enriched lead {state.lead_id}")
        return state

    except Exception as e:
        logger.error(f"Error enriching lead {state.lead_id}: {str(e)}")
        state.enrichment_status = EnrichmentStatus.FAILED
        state.last_error = str(e)
        return state