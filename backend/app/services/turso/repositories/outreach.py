from typing import List, Optional, Dict, Any
from app.schemas.outreach import OutreachEventResponse, OutreachStats
from app.services.turso.client import TursoClient
from app.utils.ids import generate_id
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class OutreachRepository:
    """
    Repository for outreach data operations
    """

    def __init__(self, client: TursoClient):
        self.client = client

    async def create_outreach_event(self, lead_id: str, event_type: str, payload: dict, external_id: Optional[str] = None) -> str:
        """Create outreach event"""
        try:
            event_id = generate_id()

            query = """
                INSERT INTO outreach_events (
                    id, lead_id, event_type, payload, external_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            """

            await self.client.execute_query(query, [
                event_id,
                lead_id,
                event_type,
                str(payload),  # Convert to JSON string
                external_id
            ])

            logger.info(f"Created outreach event {event_id} for lead {lead_id}")
            return event_id

        except Exception as e:
            logger.error(f"Error creating outreach event: {str(e)}")
            raise

    async def update_lead_outreach_status(self, lead_id: str, status: str, campaign_id: Optional[str] = None):
        """Update lead outreach status"""
        try:
            query = """
                UPDATE leads
                SET
                    outreach_status = ?,
                    smartlead_campaign_id = COALESCE(?, smartlead_campaign_id),
                    updated_at = datetime('now')
                WHERE id = ?
            """

            await self.client.execute_query(query, [status, campaign_id, lead_id])

            logger.info(f"Updated outreach status for lead {lead_id}: {status}")

        except Exception as e:
            logger.error(f"Error updating outreach status: {str(e)}")
            raise

    async def get_outreach_events(self, project_id: str) -> List[OutreachEventResponse]:
        """Get all outreach events for a project"""
        try:
            query = """
                SELECT
                    oe.id,
                    oe.lead_id,
                    oe.event_type,
                    oe.payload,
                    oe.external_id,
                    oe.created_at,
                    l.email,
                    l.first_name,
                    l.last_name,
                    l.company
                FROM outreach_events oe
                JOIN leads l ON oe.lead_id = l.id
                WHERE l.project_id = ?
                ORDER BY oe.created_at DESC
            """

            results = await self.client.fetch_all(query, [project_id])

            return [OutreachEventResponse(
                id=result["id"],
                lead_id=result["lead_id"],
                event_type=result["event_type"],
                payload=result["payload"],
                external_id=result["external_id"],
                created_at=result["created_at"],
                lead_email=result["email"],
                lead_name=f"{result['first_name']} {result['last_name']}".strip(),
                lead_company=result["company"]
            ) for result in results]

        except Exception as e:
            logger.error(f"Error getting outreach events: {str(e)}")
            raise

    async def record_reply(self, lead_id: str, reply_content: str, reply_type: str, external_id: Optional[str] = None):
        """Record incoming reply"""
        try:
            # Create reply event
            await self.create_outreach_event(
                lead_id=lead_id,
                event_type="reply",
                payload={
                    "content": reply_content,
                    "type": reply_type
                },
                external_id=external_id
            )

            # Update lead status
            await self.update_lead_outreach_status(lead_id, "replied")

            logger.info(f"Recorded reply for lead {lead_id}")

        except Exception as e:
            logger.error(f"Error recording reply: {str(e)}")
            raise

    async def get_lead_outreach_history(self, lead_id: str) -> List[OutreachEventResponse]:
        """Get outreach history for a specific lead"""
        try:
            query = """
                SELECT
                    oe.id,
                    oe.lead_id,
                    oe.event_type,
                    oe.payload,
                    oe.external_id,
                    oe.created_at,
                    l.email,
                    l.first_name,
                    l.last_name,
                    l.company
                FROM outreach_events oe
                JOIN leads l ON oe.lead_id = l.id
                WHERE oe.lead_id = ?
                ORDER BY oe.created_at ASC
            """

            results = await self.client.fetch_all(query, [lead_id])

            return [OutreachEventResponse(
                id=result["id"],
                lead_id=result["lead_id"],
                event_type=result["event_type"],
                payload=result["payload"],
                external_id=result["external_id"],
                created_at=result["created_at"],
                lead_email=result["email"],
                lead_name=f"{result['first_name']} {result['last_name']}".strip(),
                lead_company=result["company"]
            ) for result in results]

        except Exception as e:
            logger.error(f"Error getting lead outreach history: {str(e)}")
            raise

    async def get_outreach_stats(self, project_id: str) -> OutreachStats:
        """Get comprehensive outreach statistics for a project"""
        try:
            query = """
                SELECT
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'sent' THEN oe.lead_id END) as total_sent,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'delivered' THEN oe.lead_id END) as delivered,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'opened' THEN oe.lead_id END) as opened,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'clicked' THEN oe.lead_id END) as clicked,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'replied' THEN oe.lead_id END) as replied,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'bounced' THEN oe.lead_id END) as bounced,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'unsubscribed' THEN oe.lead_id END) as unsubscribed
                FROM outreach_events oe
                JOIN leads l ON oe.lead_id = l.id
                WHERE l.project_id = ?
            """

            result = await self.client.fetch_one(query, [project_id])

            return OutreachStats(
                project_id=project_id,
                total_sent=result["total_sent"] or 0,
                delivered=result["delivered"] or 0,
                opened=result["opened"] or 0,
                clicked=result["clicked"] or 0,
                replied=result["replied"] or 0,
                bounced=result["bounced"] or 0,
                unsubscribed=result["unsubscribed"] or 0
            )

        except Exception as e:
            logger.error(f"Error getting outreach stats: {str(e)}")
            raise

    async def create_outreach_event_enhanced(
        self,
        lead_id: str,
        event_type: str,
        payload: Dict[str, Any],
        external_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Create enhanced outreach event with additional metadata"""
        try:
            event_id = generate_id()

            # Prepare enhanced payload
            enhanced_payload = {
                "event_data": payload,
                "metadata": metadata or {},
                "timestamp": datetime.utcnow().isoformat(),
                "source": "ai_graph_workflow"
            }

            query = """
                INSERT INTO outreach_events (
                    id, lead_id, event_type, payload, external_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, datetime('now'))
            """

            await self.client.execute_query(query, [
                event_id,
                lead_id,
                event_type,
                json.dumps(enhanced_payload),
                external_id
            ])

            logger.info(f"Created enhanced outreach event {event_id} for lead {lead_id}")
            return event_id

        except Exception as e:
            logger.error(f"Error creating enhanced outreach event: {str(e)}")
            raise

    async def update_outreach_payload(
        self,
        lead_id: str,
        payload: Dict[str, Any],
        campaign_id: Optional[str] = None
    ) -> None:
        """Update stored outreach payload for a lead"""
        try:
            # Store as outreach event
            await self.create_outreach_event_enhanced(
                lead_id=lead_id,
                event_type="payload_prepared",
                payload=payload,
                external_id=campaign_id,
                metadata={
                    "validation_status": "prepared",
                    "payload_size": len(str(payload))
                }
            )

            logger.info(f"Updated outreach payload for lead {lead_id}")

        except Exception as e:
            logger.error(f"Error updating outreach payload: {str(e)}")
            raise

    async def track_campaign_performance(self, campaign_id: str) -> Dict[str, Any]:
        """Track performance metrics for a specific campaign"""
        try:
            query = """
                SELECT
                    COUNT(DISTINCT oe.lead_id) as total_leads,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'sent' THEN oe.lead_id END) as sent,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'delivered' THEN oe.lead_id END) as delivered,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'opened' THEN oe.lead_id END) as opened,
                    COUNT(DISTINCT CASE WHEN oe.event_type = 'replied' THEN oe.lead_id END) as replied,
                    AVG(CASE WHEN oe.event_type = 'sent' THEN
                        CAST(JSON_EXTRACT(oe.payload, '$.event_data.score') AS REAL) END) as avg_lead_score,
                    MIN(oe.created_at) as first_sent,
                    MAX(oe.created_at) as last_activity
                FROM outreach_events oe
                WHERE oe.external_id = ?
                   OR JSON_EXTRACT(oe.payload, '$.event_data.campaign_id') = ?
            """

            result = await self.client.fetch_one(query, [campaign_id, campaign_id])

            # Calculate rates
            total_sent = result["sent"] or 0
            delivered = result["delivered"] or 0
            opened = result["opened"] or 0
            replied = result["replied"] or 0

            return {
                "campaign_id": campaign_id,
                "total_leads": result["total_leads"] or 0,
                "sent": total_sent,
                "delivered": delivered,
                "opened": opened,
                "replied": replied,
                "delivery_rate": (delivered / total_sent * 100) if total_sent > 0 else 0,
                "open_rate": (opened / delivered * 100) if delivered > 0 else 0,
                "reply_rate": (replied / delivered * 100) if delivered > 0 else 0,
                "avg_lead_score": round(result["avg_lead_score"] or 0, 2),
                "first_sent": result["first_sent"],
                "last_activity": result["last_activity"]
            }

        except Exception as e:
            logger.error(f"Error tracking campaign performance: {str(e)}")
            raise

    async def get_leads_by_outreach_status(
        self,
        project_id: str,
        status: str = None
    ) -> List[Dict[str, Any]]:
        """Get leads filtered by outreach status"""
        try:
            base_query = """
                SELECT DISTINCT
                    l.id,
                    l.email,
                    l.first_name,
                    l.last_name,
                    l.company,
                    l.outreach_status,
                    l.smartlead_campaign_id,
                    ls.score,
                    ls.qualified,
                    COUNT(oe.id) as event_count,
                    MAX(oe.created_at) as last_activity
                FROM leads l
                LEFT JOIN lead_snapshots ls ON l.id = ls.lead_id
                LEFT JOIN outreach_events oe ON l.id = oe.lead_id
                WHERE l.project_id = ?
            """

            params = [project_id]

            if status:
                base_query += " AND l.outreach_status = ?"
                params.append(status)

            base_query += """
                GROUP BY l.id
                ORDER BY last_activity DESC NULLS LAST, l.created_at DESC
            """

            results = await self.client.fetch_all(base_query, params)

            return [{
                "lead_id": result["id"],
                "email": result["email"],
                "name": f"{result['first_name']} {result['last_name']}".strip(),
                "company": result["company"],
                "outreach_status": result["outreach_status"],
                "campaign_id": result["smartlead_campaign_id"],
                "score": result["score"],
                "qualified": result["qualified"],
                "event_count": result["event_count"],
                "last_activity": result["last_activity"]
            } for result in results]

        except Exception as e:
            logger.error(f"Error getting leads by outreach status: {str(e)}")
            raise

    async def process_webhook_event(
        self,
        lead_id: str,
        webhook_data: Dict[str, Any]
    ) -> str:
        """Process webhook event and update lead state accordingly"""
        try:
            event_type = webhook_data.get("event_type", "unknown").lower()

            # Create webhook event record
            event_id = await self.create_outreach_event_enhanced(
                lead_id=lead_id,
                event_type=f"webhook_{event_type}",
                payload=webhook_data,
                external_id=webhook_data.get("campaign_id"),
                metadata={
                    "source": "smartlead_webhook",
                    "processed_at": datetime.utcnow().isoformat()
                }
            )

            # Update lead outreach status based on event type
            status_mapping = {
                "sent": "sent",
                "delivered": "sent",  # Keep as sent, delivered is just confirmation
                "opened": "sent",     # Keep as sent, opened is engagement
                "clicked": "sent",    # Keep as sent, clicked is engagement
                "replied": "replied",
                "bounced": "bounced",
                "unsubscribed": "unsubscribed"
            }

            new_status = status_mapping.get(event_type)
            if new_status:
                await self.update_lead_outreach_status(lead_id, new_status)

            logger.info(f"Processed webhook event {event_type} for lead {lead_id}")
            return event_id

        except Exception as e:
            logger.error(f"Error processing webhook event: {str(e)}")
            raise