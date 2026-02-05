from ..state import LeadGraphState
from app.services.ai.llm import LLMService
import logging

logger = logging.getLogger(__name__)

async def decide_qualification(state: LeadGraphState) -> LeadGraphState:
    """
    Decide if lead is qualified based on score and AI reasoning
    """
    try:
        logger.info(f"Deciding qualification for lead {state.lead_id}")

        if state.score is None:
            raise ValueError("Cannot decide qualification without score")

        # Rule-based threshold
        threshold_qualified = state.score >= 0.7

        # AI-based reasoning for edge cases
        if 0.5 <= state.score < 0.7:
            llm_service = LLMService()
            ai_decision = await llm_service.evaluate_lead_qualification(
                state.enriched_data,
                state.score
            )
            qualified = ai_decision.get("qualified", False)
        else:
            qualified = threshold_qualified

        state.qualified = qualified

        logger.info(f"Lead {state.lead_id} qualification: {qualified} (score: {state.score})")
        return state

    except Exception as e:
        logger.error(f"Error deciding qualification for lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        return state