from ..state import LeadGraphState
from app.services.duckdb.scoring import LeadScorer
import logging

logger = logging.getLogger(__name__)

async def score_lead(state: LeadGraphState) -> LeadGraphState:
    """
    Score lead based on enriched data using deterministic rules
    """
    try:
        logger.info(f"Scoring lead {state.lead_id}")

        if not state.enriched_data:
            raise ValueError("Cannot score lead without enriched data")

        # Use DuckDB-based scoring engine
        scorer = LeadScorer()
        score = await scorer.calculate_score(state.lead_id, state.enriched_data)

        state.score = score

        logger.info(f"Lead {state.lead_id} scored: {score}")
        return state

    except Exception as e:
        logger.error(f"Error scoring lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        return state