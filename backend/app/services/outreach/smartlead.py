import aiohttp
from typing import Dict, Any, Optional, List
from app.core.config import settings
from app.schemas.outreach import SmartleadWebhook
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)

class SmartleadService:
    """
    Enhanced Smartlead integration service for outreach activation
    with improved campaign management, error handling, and lead tracking
    """

    def __init__(self):
        self.base_url = "https://server.smartlead.ai/api/v1"
        self.api_key = settings.smartlead_api_key
        self.default_campaign_id = getattr(settings, 'default_smartlead_campaign_id', 'default_campaign')
        self.session_timeout = 30  # seconds

    async def add_lead_to_campaign(
        self,
        lead_data: Dict[str, Any],
        campaign_id: Optional[str] = None,
        custom_variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Add lead to Smartlead campaign"""
        try:
            logger.info(f"Adding lead {lead_data.get('lead_id')} to Smartlead campaign")

            if not self.api_key:
                raise ValueError("Smartlead API key not configured")

            # Use default campaign if not specified
            if not campaign_id:
                campaign_id = self.default_campaign_id

            # Validate required fields
            required_fields = ["email", "lead_id"]
            missing_fields = [field for field in required_fields if not lead_data.get(field)]
            if missing_fields:
                raise ValueError(f"Missing required fields: {missing_fields}")

            # Merge custom variables
            lead_custom_vars = {
                "lead_id": lead_data.get("lead_id"),
                "score": str(lead_data.get("score", 0)),
                "qualification_reason": lead_data.get("qualification_reason", ""),
                "processing_path": lead_data.get("processing_path", "standard"),
                "enriched_at": lead_data.get("enriched_at", datetime.utcnow().isoformat()),
            }

            if custom_variables:
                lead_custom_vars.update(custom_variables)

            # Prepare payload for Smartlead
            payload = {
                "campaign_id": campaign_id,
                "leads": [{
                    "email": lead_data.get("email"),
                    "first_name": lead_data.get("first_name", ""),
                    "last_name": lead_data.get("last_name", ""),
                    "company_name": lead_data.get("company", ""),
                    "phone": lead_data.get("phone", ""),
                    "job_title": lead_data.get("title", ""),
                    "custom_variables": lead_custom_vars
                }]
            }

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            timeout = aiohttp.ClientTimeout(total=self.session_timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    f"{self.base_url}/campaigns/{campaign_id}/leads",
                    json=payload,
                    headers=headers
                ) as response:
                    response_text = await response.text()

                    if response.status == 200:
                        result = await response.json()
                    elif response.status == 400:
                        raise ValueError(f"Invalid request data: {response_text}")
                    elif response.status == 401:
                        raise ValueError("Invalid Smartlead API key")
                    elif response.status == 429:
                        raise Exception("Smartlead API rate limit exceeded")
                    elif response.status >= 500:
                        raise Exception(f"Smartlead server error: {response_text}")
                    else:
                        raise Exception(f"Smartlead API error ({response.status}): {response_text}")

                    result = await response.json() if response.status == 200 else {}

            logger.info(f"Successfully added lead to Smartlead campaign {campaign_id}")

            return {
                "success": True,
                "campaign_id": campaign_id,
                "lead_id": lead_data.get("lead_id"),
                "email": lead_data.get("email"),
                "added_at": datetime.utcnow().isoformat(),
                "smartlead_response": result
            }

        except Exception as e:
            logger.error(f"Error adding lead {lead_data.get('lead_id')} to Smartlead campaign {campaign_id}: {str(e)}")
            raise

    async def get_campaign_stats(self, campaign_id: str) -> Dict[str, Any]:
        """Get campaign statistics"""
        try:
            if not self.api_key:
                raise ValueError("Smartlead API key not configured")

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/campaigns/{campaign_id}/stats",
                    headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Smartlead API error: {error_text}")

                    return await response.json()

        except Exception as e:
            logger.error(f"Error getting campaign stats: {str(e)}")
            raise

    async def validate_webhook(self, payload: Dict[str, Any]) -> bool:
        """Validate incoming webhook from Smartlead"""
        try:
            # Basic validation - check required fields
            required_fields = ["lead_id", "event_type", "campaign_id"]

            for field in required_fields:
                if field not in payload:
                    logger.warning(f"Missing required field in webhook: {field}")
                    return False

            return True

        except Exception as e:
            logger.error(f"Error validating webhook: {str(e)}")
            return False

    async def add_leads_to_campaign_batch(
        self,
        leads_data: List[Dict[str, Any]],
        campaign_id: Optional[str] = None,
        batch_size: int = 50
    ) -> Dict[str, Any]:
        """Add multiple leads to Smartlead campaign in batches"""
        try:
            if not leads_data:
                return {"success": True, "processed": 0, "failed": 0, "results": []}

            campaign_id = campaign_id or self.default_campaign_id
            total_leads = len(leads_data)
            results = []
            failed_count = 0

            logger.info(f"Adding {total_leads} leads to Smartlead campaign {campaign_id} in batches of {batch_size}")

            # Process in batches
            for i in range(0, total_leads, batch_size):
                batch = leads_data[i:i + batch_size]
                batch_results = []

                # Process each lead in the batch individually to handle partial failures
                for lead_data in batch:
                    try:
                        result = await self.add_lead_to_campaign(lead_data, campaign_id)
                        batch_results.append(result)
                    except Exception as e:
                        failed_count += 1
                        error_result = {
                            "success": False,
                            "lead_id": lead_data.get("lead_id"),
                            "email": lead_data.get("email"),
                            "error": str(e)
                        }
                        batch_results.append(error_result)
                        logger.warning(f"Failed to add lead {lead_data.get('lead_id')}: {str(e)}")

                results.extend(batch_results)

                # Add delay between batches to respect rate limits
                if i + batch_size < total_leads:
                    await asyncio.sleep(1)

            successful_count = total_leads - failed_count

            logger.info(f"Batch processing completed: {successful_count} successful, {failed_count} failed")

            return {
                "success": True,
                "total_leads": total_leads,
                "processed": successful_count,
                "failed": failed_count,
                "campaign_id": campaign_id,
                "results": results
            }

        except Exception as e:
            logger.error(f"Error in batch lead processing: {str(e)}")
            raise

    async def get_campaign_details(self, campaign_id: str) -> Dict[str, Any]:
        """Get detailed campaign information"""
        try:
            if not self.api_key:
                raise ValueError("Smartlead API key not configured")

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            timeout = aiohttp.ClientTimeout(total=self.session_timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    f"{self.base_url}/campaigns/{campaign_id}",
                    headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Smartlead API error: {error_text}")

                    return await response.json()

        except Exception as e:
            logger.error(f"Error getting campaign details: {str(e)}")
            raise

    async def get_lead_status(self, campaign_id: str, lead_email: str) -> Dict[str, Any]:
        """Get status of a specific lead in a campaign"""
        try:
            if not self.api_key:
                raise ValueError("Smartlead API key not configured")

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            timeout = aiohttp.ClientTimeout(total=self.session_timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    f"{self.base_url}/campaigns/{campaign_id}/leads",
                    params={"email": lead_email},
                    headers=headers
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Smartlead API error: {error_text}")

                    return await response.json()

        except Exception as e:
            logger.error(f"Error getting lead status: {str(e)}")
            raise

    async def process_webhook(self, webhook_data: SmartleadWebhook) -> Dict[str, Any]:
        """Process incoming Smartlead webhook with enhanced validation"""
        try:
            logger.info(f"Processing Smartlead webhook for lead {webhook_data.lead_id}, event: {webhook_data.event_type}")

            # Enhanced validation
            if not webhook_data.lead_id:
                raise ValueError("Missing lead_id in webhook")

            if not webhook_data.campaign_id:
                raise ValueError("Missing campaign_id in webhook")

            if not webhook_data.event_type:
                raise ValueError("Missing event_type in webhook")

            # Process different event types
            event_type = webhook_data.event_type.lower()

            if event_type in ['sent', 'delivered', 'opened', 'clicked']:
                # Positive engagement events
                return {
                    "success": True,
                    "action": "track_engagement",
                    "lead_id": webhook_data.lead_id,
                    "event_type": event_type,
                    "timestamp": webhook_data.timestamp or datetime.utcnow(),
                    "metadata": webhook_data.metadata or {}
                }

            elif event_type == 'replied':
                # Reply received - trigger reply processing
                return {
                    "success": True,
                    "action": "process_reply",
                    "lead_id": webhook_data.lead_id,
                    "reply_content": webhook_data.message or "",
                    "timestamp": webhook_data.timestamp or datetime.utcnow(),
                    "metadata": webhook_data.metadata or {}
                }

            elif event_type in ['bounced', 'unsubscribed']:
                # Negative events - update lead status
                return {
                    "success": True,
                    "action": "update_lead_status",
                    "lead_id": webhook_data.lead_id,
                    "status": "inactive",
                    "reason": event_type,
                    "timestamp": webhook_data.timestamp or datetime.utcnow(),
                    "metadata": webhook_data.metadata or {}
                }

            else:
                # Unknown event type
                logger.warning(f"Unknown webhook event type: {event_type}")
                return {
                    "success": True,
                    "action": "log_event",
                    "lead_id": webhook_data.lead_id,
                    "event_type": event_type,
                    "timestamp": webhook_data.timestamp or datetime.utcnow(),
                    "metadata": webhook_data.metadata or {}
                }

        except Exception as e:
            logger.error(f"Error processing webhook: {str(e)}")
            raise

    async def health_check(self) -> Dict[str, Any]:
        """Check if Smartlead API is accessible"""
        try:
            if not self.api_key:
                return {"healthy": False, "error": "API key not configured"}

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    f"{self.base_url}/campaigns",
                    headers=headers
                ) as response:
                    if response.status == 200:
                        return {"healthy": True, "status": "connected"}
                    elif response.status == 401:
                        return {"healthy": False, "error": "Invalid API key"}
                    else:
                        return {"healthy": False, "error": f"API returned status {response.status}"}

        except asyncio.TimeoutError:
            return {"healthy": False, "error": "Connection timeout"}
        except Exception as e:
            return {"healthy": False, "error": str(e)}