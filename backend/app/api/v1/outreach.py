from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, Query
from typing import List, Optional
from app.schemas.outreach import (
    OutreachSendRequest,
    OutreachEventResponse,
    OutreachStats,
    SmartleadWebhook,
    ReplyProcessRequest
)
from app.services.turso.repositories.outreach import OutreachRepository
from app.services.outreach.smartlead import SmartleadService
from app.graph.graph import AIGraph
from app.api.deps import get_turso_client
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/send")
async def send_outreach(
    outreach_request: OutreachSendRequest,
    background_tasks: BackgroundTasks,
    turso_client = Depends(get_turso_client)
):
    """Enhanced outreach sending with campaign support and validation"""
    try:
        repository = OutreachRepository(turso_client)

        # Validate request
        if not outreach_request.lead_ids:
            raise HTTPException(status_code=400, detail="No lead IDs provided")

        # Validate Smartlead connection if campaign specified
        if outreach_request.campaign_id:
            smartlead_service = SmartleadService()
            health_check = await smartlead_service.health_check()
            if not health_check["healthy"]:
                raise HTTPException(
                    status_code=503,
                    detail=f"Smartlead API not accessible: {health_check['error']}"
                )

        # Process outreach via enhanced AI Graph
        background_tasks.add_task(
            AIGraph.process_outreach,
            outreach_request.project_id,
            outreach_request.lead_ids,
            outreach_request.campaign_id,
            10  # batch_size
        )

        logger.info(
            f"Outreach initiated for {len(outreach_request.lead_ids)} leads "
            f"in project {outreach_request.project_id}"
        )

        return {
            "message": "Enhanced outreach process initiated",
            "lead_count": len(outreach_request.lead_ids),
            "campaign_id": outreach_request.campaign_id,
            "project_id": outreach_request.project_id
        }

    except Exception as e:
        logger.error(f"Error initiating outreach: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/events/{project_id}", response_model=List[OutreachEventResponse])
async def get_outreach_events(
    project_id: str,
    turso_client = Depends(get_turso_client)
):
    """Get outreach events for a project"""
    try:
        repository = OutreachRepository(turso_client)
        return await repository.get_outreach_events(project_id)
    except Exception as e:
        logger.error(f"Error getting outreach events: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{project_id}", response_model=OutreachStats)
async def get_outreach_stats(
    project_id: str,
    turso_client = Depends(get_turso_client)
):
    """Get comprehensive outreach statistics for a project"""
    try:
        repository = OutreachRepository(turso_client)
        return await repository.get_outreach_stats(project_id)
    except Exception as e:
        logger.error(f"Error getting outreach stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/leads/{project_id}")
async def get_leads_by_outreach_status(
    project_id: str,
    status: Optional[str] = Query(None, description="Filter by outreach status"),
    turso_client = Depends(get_turso_client)
):
    """Get leads filtered by outreach status"""
    try:
        repository = OutreachRepository(turso_client)
        return await repository.get_leads_by_outreach_status(project_id, status)
    except Exception as e:
        logger.error(f"Error getting leads by outreach status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaign/{campaign_id}/performance")
async def get_campaign_performance(
    campaign_id: str,
    turso_client = Depends(get_turso_client)
):
    """Get performance metrics for a specific Smartlead campaign"""
    try:
        repository = OutreachRepository(turso_client)
        return await repository.track_campaign_performance(campaign_id)
    except Exception as e:
        logger.error(f"Error getting campaign performance: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/lead/{lead_id}/history", response_model=List[OutreachEventResponse])
async def get_lead_outreach_history(
    lead_id: str,
    turso_client = Depends(get_turso_client)
):
    """Get complete outreach history for a specific lead"""
    try:
        repository = OutreachRepository(turso_client)
        return await repository.get_lead_outreach_history(lead_id)
    except Exception as e:
        logger.error(f"Error getting lead outreach history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook/smartlead")
async def handle_smartlead_webhook(
    webhook_data: SmartleadWebhook,
    turso_client = Depends(get_turso_client)
):
    """Handle incoming webhooks from Smartlead"""
    try:
        repository = OutreachRepository(turso_client)
        smartlead_service = SmartleadService()

        # Process webhook through Smartlead service
        webhook_result = await smartlead_service.process_webhook(webhook_data)

        # Store webhook event in database
        event_id = await repository.process_webhook_event(
            webhook_data.lead_id,
            webhook_data.dict()
        )

        # Process reply if it's a reply event
        if webhook_result.get("action") == "process_reply":
            background_tasks = BackgroundTasks()
            background_tasks.add_task(
                AIGraph.process_reply,
                webhook_data.lead_id,
                webhook_result.get("reply_content", ""),
                "positive"  # Default reply type, could be enhanced with AI classification
            )

        logger.info(f"Processed Smartlead webhook for lead {webhook_data.lead_id}")

        return {
            "success": True,
            "event_id": event_id,
            "action_taken": webhook_result.get("action"),
            "lead_id": webhook_data.lead_id
        }

    except Exception as e:
        logger.error(f"Error processing Smartlead webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reply/process")
async def process_reply(
    reply_request: ReplyProcessRequest,
    background_tasks: BackgroundTasks,
    turso_client = Depends(get_turso_client)
):
    """Process an incoming reply manually"""
    try:
        repository = OutreachRepository(turso_client)

        # Record the reply
        await repository.record_reply(
            reply_request.lead_id,
            reply_request.reply_content,
            reply_request.reply_type or "neutral",
            reply_request.external_id
        )

        # Process via AI Graph
        background_tasks.add_task(
            AIGraph.process_reply,
            reply_request.lead_id,
            reply_request.reply_content,
            reply_request.reply_type or "neutral"
        )

        logger.info(f"Reply processing initiated for lead {reply_request.lead_id}")

        return {
            "message": "Reply processing initiated",
            "lead_id": reply_request.lead_id
        }

    except Exception as e:
        logger.error(f"Error processing reply: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health/smartlead")
async def check_smartlead_health():
    """Check Smartlead API connectivity and health"""
    try:
        smartlead_service = SmartleadService()
        health_result = await smartlead_service.health_check()

        if health_result["healthy"]:
            return {
                "status": "healthy",
                "smartlead_connected": True,
                "details": health_result
            }
        else:
            return {
                "status": "unhealthy",
                "smartlead_connected": False,
                "error": health_result.get("error"),
                "details": health_result
            }

    except Exception as e:
        logger.error(f"Error checking Smartlead health: {str(e)}")
        return {
            "status": "error",
            "smartlead_connected": False,
            "error": str(e)
        }