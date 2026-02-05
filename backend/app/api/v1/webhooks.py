from fastapi import APIRouter, Depends, Request
from app.services.turso.repositories.outreach import OutreachRepository
from app.graph.graph import AIGraph
from app.api.deps import get_turso_client

router = APIRouter()

@router.post("/smartlead")
async def smartlead_webhook(
    request: Request,
    turso_client = Depends(get_turso_client)
):
    payload = await request.json()

    # Process reply via AI Graph
    await AIGraph.process_reply(
        lead_id=payload.get("lead_id"),
        reply_content=payload.get("message"),
        reply_type=payload.get("event_type")
    )

    return {"message": "Webhook processed"}

@router.post("/test")
async def test_webhook(payload: dict):
    return {"received": payload}