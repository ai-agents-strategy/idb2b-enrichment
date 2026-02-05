from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class OutreachSendRequest(BaseModel):
    project_id: str
    lead_ids: List[str]
    campaign_id: Optional[str] = None
    message_template: Optional[str] = None

class OutreachEventResponse(BaseModel):
    id: str
    lead_id: str
    event_type: str  # sent, delivered, opened, clicked, replied, bounced
    payload: str  # JSON string
    external_id: Optional[str] = None
    created_at: Optional[datetime] = None
    lead_email: Optional[str] = None
    lead_name: Optional[str] = None
    lead_company: Optional[str] = None

    class Config:
        from_attributes = True

class OutreachStats(BaseModel):
    project_id: str
    total_sent: int = 0
    delivered: int = 0
    opened: int = 0
    clicked: int = 0
    replied: int = 0
    bounced: int = 0
    unsubscribed: int = 0

class ReplyProcessRequest(BaseModel):
    lead_id: str
    reply_content: str
    reply_type: Optional[str] = None
    external_id: Optional[str] = None

class SmartleadWebhook(BaseModel):
    lead_id: str
    campaign_id: str
    event_type: str
    message: Optional[str] = None
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None