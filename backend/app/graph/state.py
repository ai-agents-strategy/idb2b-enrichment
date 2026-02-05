from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from enum import Enum
from datetime import datetime

class EnrichmentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"

class OutreachStatus(str, Enum):
    NOT_SENT = "not_sent"
    PREPARING = "preparing"
    SENT = "sent"
    REPLIED = "replied"
    BOUNCED = "bounced"
    FAILED = "failed"
    RETRYING = "retrying"

class ReplyType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    UNSUBSCRIBE = "unsubscribe"

class NextAction(str, Enum):
    NONE = "none"
    FOLLOW_UP = "follow_up"
    HAND_TO_SALES = "hand_to_sales"
    WHATSAPP_FOLLOW_UP = "whatsapp_follow_up"

class WorkflowStage(str, Enum):
    ENRICHMENT = "enrichment"
    SCORING = "scoring"
    QUALIFICATION = "qualification"
    OUTREACH_PREP = "outreach_prep"
    OUTREACH_SEND = "outreach_send"
    REPLY_WAIT = "reply_wait"
    REPLY_PROCESS = "reply_process"
    COMPLETED = "completed"
    FAILED = "failed"

class ProcessingPath(str, Enum):
    STANDARD = "standard"           # Normal qualification path
    FAST_TRACK = "fast_track"       # High-score leads (≥ 0.8)
    AI_REVIEW = "ai_review"         # Edge cases requiring AI decision
    REJECTED = "rejected"           # Low-score leads (< 0.5)
    RETRY = "retry"                 # Failed operations needing retry

class RetryConfig(BaseModel):
    max_attempts: int = 3
    backoff_multiplier: float = 2.0
    base_delay_seconds: float = 1.0

class StateTransition(BaseModel):
    from_stage: WorkflowStage
    to_stage: WorkflowStage
    timestamp: datetime
    reason: Optional[str] = None
    error: Optional[str] = None

class LeadGraphState(BaseModel):
    lead_id: str
    project_id: str

    # Workflow management
    current_stage: WorkflowStage = WorkflowStage.ENRICHMENT
    processing_path: ProcessingPath = ProcessingPath.STANDARD
    transitions: List[StateTransition] = []

    # Enrichment
    enrichment_status: EnrichmentStatus = EnrichmentStatus.PENDING
    enriched_data: Optional[Dict[str, Any]] = None

    # Scoring
    score: Optional[float] = None
    score_breakdown: Optional[Dict[str, Any]] = None
    qualified: Optional[bool] = None
    qualification_reason: Optional[str] = None

    # Outreach
    outreach_status: OutreachStatus = OutreachStatus.NOT_SENT
    outreach_sent: Optional[bool] = False
    smartlead_campaign_id: Optional[str] = None
    outreach_payload: Optional[Dict[str, Any]] = None

    # Reply processing
    reply_type: Optional[ReplyType] = None
    reply_content: Optional[str] = None
    reply_confidence: Optional[float] = None

    # Next action
    next_action: NextAction = NextAction.NONE

    # Error handling and retry
    last_error: Optional[str] = None
    retry_count: int = 0
    retry_config: RetryConfig = RetryConfig()
    max_retries_reached: bool = False

    # Metadata
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_processing_time: Optional[float] = None

    def add_transition(self, to_stage: WorkflowStage, reason: Optional[str] = None, error: Optional[str] = None):
        """Add a state transition to the history"""
        transition = StateTransition(
            from_stage=self.current_stage,
            to_stage=to_stage,
            timestamp=datetime.utcnow(),
            reason=reason,
            error=error
        )
        self.transitions.append(transition)
        self.current_stage = to_stage

    def can_retry(self) -> bool:
        """Check if this operation can be retried"""
        return self.retry_count < self.retry_config.max_attempts and not self.max_retries_reached

    def should_fast_track(self) -> bool:
        """Check if lead should be fast-tracked based on score"""
        return self.score is not None and self.score >= 0.8

    def needs_ai_review(self) -> bool:
        """Check if lead needs AI review for edge cases"""
        return self.score is not None and 0.5 <= self.score < 0.7

    def should_reject(self) -> bool:
        """Check if lead should be automatically rejected"""
        return self.score is not None and self.score < 0.5