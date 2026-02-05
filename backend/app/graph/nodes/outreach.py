from ..state import LeadGraphState, OutreachStatus
from app.services.outreach.smartlead import SmartleadService
from app.services.outreach.payload import OutreachPayloadBuilder
from app.services.turso.repositories.outreach import OutreachRepository
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

async def prepare_and_send_outreach(state: LeadGraphState) -> LeadGraphState:
    """
    Enhanced outreach preparation and sending with comprehensive payload building,
    validation, and state tracking.
    """
    try:
        logger.info(f"Preparing enhanced outreach for lead {state.lead_id}")

        if not state.qualified:
            logger.info(f"Lead {state.lead_id} not qualified, skipping outreach")
            state.outreach_status = OutreachStatus.NOT_SENT
            return state

        if not state.enriched_data:
            raise ValueError("Cannot prepare outreach without enriched data")

        # Initialize services
        payload_builder = OutreachPayloadBuilder()
        smartlead_service = SmartleadService()

        # Build comprehensive outreach payload
        logger.info(f"Building outreach payload for lead {state.lead_id}")
        outreach_payload = payload_builder.build_payload(
            state,
            campaign_id=getattr(state, 'target_campaign_id', None)
        )

        # Validate payload
        validation_result = payload_builder.validate_payload(outreach_payload)
        if not validation_result["valid"]:
            error_msg = f"Payload validation failed: {validation_result['errors']}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        if validation_result["warnings"]:
            logger.warning(f"Payload warnings for lead {state.lead_id}: {validation_result['warnings']}")

        # Store payload in state
        state.outreach_payload = outreach_payload
        state.outreach_status = OutreachStatus.PREPARING

        # Send to Smartlead
        logger.info(f"Sending outreach to Smartlead for lead {state.lead_id}")
        campaign_result = await smartlead_service.add_lead_to_campaign(
            outreach_payload,
            campaign_id=outreach_payload.get("campaign_id"),
            custom_variables=outreach_payload.get("custom_variables")
        )

        # Update state with successful result
        state.outreach_sent = True
        state.outreach_status = OutreachStatus.SENT
        state.smartlead_campaign_id = campaign_result.get("campaign_id")

        # Create outreach event record
        await _create_outreach_event(
            state,
            "sent",
            {
                "smartlead_response": campaign_result,
                "payload_summary": {
                    "email": outreach_payload.get("email"),
                    "company": outreach_payload.get("company"),
                    "score": outreach_payload.get("score"),
                    "processing_path": outreach_payload.get("processing_path")
                }
            }
        )

        logger.info(f"Successfully sent outreach for lead {state.lead_id} to campaign {state.smartlead_campaign_id}")
        return state

    except Exception as e:
        error_msg = f"Error in outreach process for lead {state.lead_id}: {str(e)}"
        logger.error(error_msg)

        # Update state with error
        state.last_error = str(e)
        state.outreach_status = OutreachStatus.FAILED

        # Create failed outreach event
        try:
            await _create_outreach_event(
                state,
                "failed",
                {"error": str(e), "stage": "preparation_or_sending"}
            )
        except Exception as event_error:
            logger.error(f"Failed to create outreach event: {str(event_error)}")

        return state


async def prepare_outreach_payload(state: LeadGraphState) -> LeadGraphState:
    """
    Prepare outreach payload without sending (for preview/validation)
    """
    try:
        logger.info(f"Preparing outreach payload for lead {state.lead_id}")

        if not state.qualified:
            logger.info(f"Lead {state.lead_id} not qualified for outreach preparation")
            return state

        if not state.enriched_data:
            raise ValueError("Cannot prepare outreach without enriched data")

        # Initialize payload builder
        payload_builder = OutreachPayloadBuilder()

        # Build payload
        outreach_payload = payload_builder.build_payload(state)

        # Validate payload
        validation_result = payload_builder.validate_payload(outreach_payload)
        if not validation_result["valid"]:
            error_msg = f"Payload validation failed: {validation_result['errors']}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Store payload and validation results in state
        state.outreach_payload = outreach_payload
        state.outreach_status = OutreachStatus.PREPARING

        logger.info(f"Successfully prepared outreach payload for lead {state.lead_id}")
        return state

    except Exception as e:
        logger.error(f"Error preparing outreach payload for lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        return state


async def send_prepared_outreach(state: LeadGraphState) -> LeadGraphState:
    """
    Send previously prepared outreach payload to Smartlead
    """
    try:
        logger.info(f"Sending prepared outreach for lead {state.lead_id}")

        if not state.outreach_payload:
            raise ValueError("No outreach payload prepared")

        if state.outreach_status != OutreachStatus.PREPARING:
            raise ValueError(f"Invalid outreach status for sending: {state.outreach_status}")

        # Initialize Smartlead service
        smartlead_service = SmartleadService()

        # Send to Smartlead
        campaign_result = await smartlead_service.add_lead_to_campaign(
            state.outreach_payload,
            campaign_id=state.outreach_payload.get("campaign_id"),
            custom_variables=state.outreach_payload.get("custom_variables")
        )

        # Update state
        state.outreach_sent = True
        state.outreach_status = OutreachStatus.SENT
        state.smartlead_campaign_id = campaign_result.get("campaign_id")

        # Create outreach event
        await _create_outreach_event(
            state,
            "sent",
            {"smartlead_response": campaign_result}
        )

        logger.info(f"Successfully sent prepared outreach for lead {state.lead_id}")
        return state

    except Exception as e:
        logger.error(f"Error sending prepared outreach for lead {state.lead_id}: {str(e)}")
        state.last_error = str(e)
        state.outreach_status = OutreachStatus.FAILED

        # Create failed outreach event
        try:
            await _create_outreach_event(
                state,
                "failed",
                {"error": str(e), "stage": "sending"}
            )
        except Exception as event_error:
            logger.error(f"Failed to create outreach event: {str(event_error)}")

        return state


async def _create_outreach_event(
    state: LeadGraphState,
    event_type: str,
    payload: dict
) -> None:
    """
    Create an outreach event record in TursoDB
    """
    try:
        # Import here to avoid circular imports
        from app.services.turso.client import TursoClient

        turso_client = TursoClient()
        await turso_client.initialize()

        repository = OutreachRepository(turso_client)

        await repository.create_outreach_event(
            lead_id=state.lead_id,
            event_type=event_type,
            payload=payload,
            external_id=state.smartlead_campaign_id
        )

        logger.info(f"Created outreach event '{event_type}' for lead {state.lead_id}")

    except Exception as e:
        logger.error(f"Failed to create outreach event for lead {state.lead_id}: {str(e)}")
        # Don't raise here as this is a side effect, not critical to main flow