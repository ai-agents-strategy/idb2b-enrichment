from ..state import LeadGraphState, ReplyType, NextAction
from app.services.ai.classifiers import ReplyClassifier
import logging

logger = logging.getLogger(__name__)

async def classify_reply(state: LeadGraphState) -> LeadGraphState:
    """
    Classify incoming reply using AI
    """
    try:
        logger.info(f"Classifying reply for lead {state.lead_id}")

        if not state.reply_content:
            raise ValueError("Cannot classify empty reply")

        # Use AI to classify reply
        classifier = ReplyClassifier()
        classification = await classifier.classify_reply(state.reply_content)

        state.reply_type = ReplyType(classification.get("type", "neutral"))

        logger.info(f"Reply classified as {state.reply_type} for lead {state.lead_id}")
        return state

    except Exception as e:
        logger.error(f"Error classifying reply for lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        return state

async def decide_next_action(state: LeadGraphState) -> LeadGraphState:
    """
    Decide next action based on reply classification
    """
    try:
        logger.info(f"Deciding next action for lead {state.lead_id}")

        if not state.reply_type:
            state.next_action = NextAction.NONE
            return state

        # Decision logic based on reply type
        if state.reply_type == ReplyType.POSITIVE:
            state.next_action = NextAction.HAND_TO_SALES
        elif state.reply_type == ReplyType.NEUTRAL:
            state.next_action = NextAction.FOLLOW_UP
        elif state.reply_type == ReplyType.NEGATIVE:
            state.next_action = NextAction.NONE
        elif state.reply_type == ReplyType.UNSUBSCRIBE:
            state.next_action = NextAction.NONE

        logger.info(f"Next action for lead {state.lead_id}: {state.next_action}")
        return state

    except Exception as e:
        logger.error(f"Error deciding next action for lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        return state