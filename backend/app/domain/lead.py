from typing import Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class LeadStatus(str, Enum):
    RAW = "raw"
    ENRICHING = "enriching"
    ENRICHED = "enriched"
    QUALIFIED = "qualified"
    OUTREACH_READY = "outreach_ready"
    OUTREACH_SENT = "outreach_sent"
    REPLIED = "replied"

class EnrichmentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

class OutreachStatus(str, Enum):
    NOT_SENT = "not_sent"
    SENT = "sent"
    DELIVERED = "delivered"
    OPENED = "opened"
    CLICKED = "clicked"
    REPLIED = "replied"
    BOUNCED = "bounced"
    UNSUBSCRIBED = "unsubscribed"

@dataclass
class Lead:
    """
    Core Lead domain model
    """
    id: str
    project_id: str
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None

    # Enrichment
    raw_data: Optional[Dict[str, Any]] = None
    enriched_data: Optional[Dict[str, Any]] = None
    enrichment_status: EnrichmentStatus = EnrichmentStatus.PENDING

    # Scoring
    score: Optional[float] = None
    qualified: Optional[bool] = None
    qualification_reason: Optional[str] = None

    # Outreach
    outreach_status: OutreachStatus = OutreachStatus.NOT_SENT
    smartlead_campaign_id: Optional[str] = None
    last_outreach_at: Optional[datetime] = None

    # Replies
    reply_count: int = 0
    last_reply_at: Optional[datetime] = None
    last_reply_type: Optional[str] = None

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def full_name(self) -> str:
        """Get full name"""
        parts = []
        if self.first_name:
            parts.append(self.first_name)
        if self.last_name:
            parts.append(self.last_name)
        return " ".join(parts) if parts else "Unknown"

    @property
    def is_enriched(self) -> bool:
        """Check if lead is enriched"""
        return self.enrichment_status == EnrichmentStatus.COMPLETED and self.enriched_data is not None

    @property
    def is_qualified(self) -> bool:
        """Check if lead is qualified"""
        return self.qualified is True and self.score is not None and self.score > 0.5

    @property
    def can_send_outreach(self) -> bool:
        """Check if lead can receive outreach"""
        return (
            self.is_qualified and
            self.outreach_status in [OutreachStatus.NOT_SENT, OutreachStatus.BOUNCED] and
            self.enriched_data is not None
        )

    def qualify(self, score: float, reason: Optional[str] = None):
        """Qualify the lead"""
        self.score = score
        self.qualified = score >= 0.5
        self.qualification_reason = reason

    def mark_enriched(self, enriched_data: Dict[str, Any]):
        """Mark lead as enriched"""
        self.enriched_data = enriched_data
        self.enrichment_status = EnrichmentStatus.COMPLETED

    def mark_outreach_sent(self, campaign_id: Optional[str] = None):
        """Mark outreach as sent"""
        self.outreach_status = OutreachStatus.SENT
        self.smartlead_campaign_id = campaign_id
        self.last_outreach_at = datetime.utcnow()

    def record_reply(self, reply_type: Optional[str] = None):
        """Record a reply"""
        self.reply_count += 1
        self.last_reply_at = datetime.utcnow()
        self.last_reply_type = reply_type
        self.outreach_status = OutreachStatus.REPLIED