from typing import Optional, List
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class ProjectStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"

@dataclass
class Project:
    """
    Core Project domain model
    """
    id: str
    name: str
    description: Optional[str] = None
    created_by: str
    status: ProjectStatus = ProjectStatus.ACTIVE

    # Statistics
    total_leads: int = 0
    enriched_leads: int = 0
    qualified_leads: int = 0
    outreach_sent: int = 0
    replies_received: int = 0

    # Settings
    qualification_threshold: float = 0.5
    auto_outreach_enabled: bool = False
    smartlead_campaign_id: Optional[str] = None

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def enrichment_rate(self) -> float:
        """Calculate enrichment rate"""
        if self.total_leads == 0:
            return 0.0
        return self.enriched_leads / self.total_leads

    @property
    def qualification_rate(self) -> float:
        """Calculate qualification rate"""
        if self.enriched_leads == 0:
            return 0.0
        return self.qualified_leads / self.enriched_leads

    @property
    def reply_rate(self) -> float:
        """Calculate reply rate"""
        if self.outreach_sent == 0:
            return 0.0
        return self.replies_received / self.outreach_sent

    def update_stats(self, total_leads: int, enriched_leads: int, qualified_leads: int,
                    outreach_sent: int, replies_received: int):
        """Update project statistics"""
        self.total_leads = total_leads
        self.enriched_leads = enriched_leads
        self.qualified_leads = qualified_leads
        self.outreach_sent = outreach_sent
        self.replies_received = replies_received

    def is_active(self) -> bool:
        """Check if project is active"""
        return self.status == ProjectStatus.ACTIVE

    def pause(self):
        """Pause the project"""
        self.status = ProjectStatus.PAUSED

    def resume(self):
        """Resume the project"""
        self.status = ProjectStatus.ACTIVE

    def complete(self):
        """Mark project as completed"""
        self.status = ProjectStatus.COMPLETED

    def archive(self):
        """Archive the project"""
        self.status = ProjectStatus.ARCHIVED