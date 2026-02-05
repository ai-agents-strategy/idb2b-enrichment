import pytest
import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from app.graph.orchestrator import WorkflowOrchestrator
from app.graph.state import (
    LeadGraphState,
    WorkflowStage,
    ProcessingPath,
    EnrichmentStatus,
    OutreachStatus,
    RetryConfig
)

@pytest.mark.asyncio
async def test_enhanced_workflow_standard_path():
    """Test the enhanced workflow with a standard processing path"""
    orchestrator = WorkflowOrchestrator()

    # Mock the node functions
    original_enrich = orchestrator._handle_enrichment
    original_score = orchestrator._handle_scoring
    original_qualify = orchestrator._handle_qualification
    original_outreach_prep = orchestrator._handle_outreach_prep
    original_outreach_send = orchestrator._handle_outreach_send

    async def mock_enrich(state):
        state.enriched_data = {"company": "TestCorp", "industry": "Technology"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.75  # Standard path score
        state.score_breakdown = {"email": 30, "company": 25, "industry": 20}
        return state

    async def mock_qualify(state):
        state.qualified = True
        state.qualification_reason = "High score qualification"
        return state

    async def mock_outreach_prep(state):
        state.outreach_status = OutreachStatus.PREPARING
        state.outreach_payload = {"template": "standard"}
        return state

    async def mock_outreach_send(state):
        state.outreach_status = OutreachStatus.SENT
        state.outreach_sent = True
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score
    orchestrator._handle_qualification = mock_qualify
    orchestrator._handle_outreach_prep = mock_outreach_prep
    orchestrator._handle_outreach_send = mock_outreach_send

    # Create initial state
    state = LeadGraphState(
        lead_id="test-lead-123",
        project_id="test-project-456"
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify workflow completion
    assert result.current_stage == WorkflowStage.COMPLETED
    assert result.processing_path == ProcessingPath.STANDARD
    assert result.qualified is True
    assert result.score == 0.75
    assert result.outreach_sent is True
    assert len(result.transitions) > 0
    assert result.started_at is not None
    assert result.completed_at is not None
    assert result.total_processing_time is not None

@pytest.mark.asyncio
async def test_enhanced_workflow_fast_track_path():
    """Test the enhanced workflow with fast-track processing"""
    orchestrator = WorkflowOrchestrator()

    async def mock_enrich(state):
        state.enriched_data = {"company": "BigTechCorp", "industry": "Technology"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.85  # Fast-track score
        state.score_breakdown = {"email": 30, "company": 25, "industry": 20, "title": 25}
        return state

    async def mock_qualify(state):
        state.qualified = True
        state.qualification_reason = "Fast-track qualification (high score)"
        return state

    async def mock_outreach_prep(state):
        state.outreach_status = OutreachStatus.PREPARING
        return state

    async def mock_outreach_send(state):
        state.outreach_status = OutreachStatus.SENT
        state.outreach_sent = True
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score
    orchestrator._handle_qualification = mock_qualify
    orchestrator._handle_outreach_prep = mock_outreach_prep
    orchestrator._handle_outreach_send = mock_outreach_send

    # Create initial state
    state = LeadGraphState(
        lead_id="test-lead-456",
        project_id="test-project-789"
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify fast-track processing
    assert result.current_stage == WorkflowStage.COMPLETED
    assert result.processing_path == ProcessingPath.FAST_TRACK
    assert result.qualified is True
    assert result.score == 0.85
    assert result.should_fast_track() is True

@pytest.mark.asyncio
async def test_enhanced_workflow_ai_review_path():
    """Test the enhanced workflow with AI review path"""
    orchestrator = WorkflowOrchestrator()

    async def mock_enrich(state):
        state.enriched_data = {"company": "MediumCorp", "industry": "Consulting"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.6  # AI review zone
        state.score_breakdown = {"email": 30, "company": 15}
        return state

    async def mock_qualify(state):
        state.qualified = True  # AI decides to qualify
        state.qualification_reason = "AI review qualified edge case"
        return state

    async def mock_outreach_prep(state):
        state.outreach_status = OutreachStatus.PREPARING
        return state

    async def mock_outreach_send(state):
        state.outreach_status = OutreachStatus.SENT
        state.outreach_sent = True
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score
    orchestrator._handle_qualification = mock_qualify
    orchestrator._handle_outreach_prep = mock_outreach_prep
    orchestrator._handle_outreach_send = mock_outreach_send

    # Create initial state
    state = LeadGraphState(
        lead_id="test-lead-789",
        project_id="test-project-012"
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify AI review processing
    assert result.current_stage == WorkflowStage.COMPLETED
    assert result.processing_path == ProcessingPath.AI_REVIEW
    assert result.qualified is True
    assert result.needs_ai_review() is True

@pytest.mark.asyncio
async def test_enhanced_workflow_rejection_path():
    """Test the enhanced workflow with automatic rejection"""
    orchestrator = WorkflowOrchestrator()

    async def mock_enrich(state):
        state.enriched_data = {"company": "SmallCorp", "industry": "Other"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.3  # Rejection score
        state.score_breakdown = {"email": 15, "company": 5}
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score

    # Create initial state
    state = LeadGraphState(
        lead_id="test-lead-reject",
        project_id="test-project-reject"
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify automatic rejection
    assert result.current_stage == WorkflowStage.COMPLETED
    assert result.processing_path == ProcessingPath.REJECTED
    assert result.qualified is False
    assert result.should_reject() is True
    assert "rejected due to low score" in result.transitions[-1].reason.lower()

@pytest.mark.asyncio
async def test_enhanced_workflow_retry_logic():
    """Test the enhanced workflow with retry logic"""
    orchestrator = WorkflowOrchestrator()

    call_count = 0

    async def mock_enrich_with_failure(state):
        nonlocal call_count
        call_count += 1
        if call_count <= 2:  # Fail first two attempts
            raise Exception("Temporary enrichment failure")
        else:  # Succeed on third attempt
            state.enriched_data = {"company": "TestCorp"}
            state.enrichment_status = EnrichmentStatus.COMPLETED
            return state

    async def mock_score(state):
        state.score = 0.75
        return state

    async def mock_qualify(state):
        state.qualified = True
        return state

    async def mock_outreach_prep(state):
        state.outreach_status = OutreachStatus.PREPARING
        return state

    async def mock_outreach_send(state):
        state.outreach_status = OutreachStatus.SENT
        state.outreach_sent = True
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich_with_failure
    orchestrator._handle_scoring = mock_score
    orchestrator._handle_qualification = mock_qualify
    orchestrator._handle_outreach_prep = mock_outreach_prep
    orchestrator._handle_outreach_send = mock_outreach_send

    # Create initial state with faster retry config for testing
    state = LeadGraphState(
        lead_id="test-lead-retry",
        project_id="test-project-retry",
        retry_config=RetryConfig(max_attempts=3, base_delay_seconds=0.01)  # Fast retry for test
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify successful completion after retries
    assert result.current_stage == WorkflowStage.COMPLETED
    assert result.retry_count == 2  # Two failures, third success
    assert result.qualified is True
    assert call_count == 3
    assert not result.max_retries_reached

@pytest.mark.asyncio
async def test_enhanced_workflow_max_retries_exceeded():
    """Test the enhanced workflow when max retries are exceeded"""
    orchestrator = WorkflowOrchestrator()

    async def mock_enrich_always_fail(state):
        raise Exception("Persistent enrichment failure")

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich_always_fail

    # Create initial state with limited retries
    state = LeadGraphState(
        lead_id="test-lead-fail",
        project_id="test-project-fail",
        retry_config=RetryConfig(max_attempts=2, base_delay_seconds=0.01)  # Only 2 attempts
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify failure after max retries
    assert result.current_stage == WorkflowStage.FAILED
    assert result.retry_count == 2
    assert result.max_retries_reached is True
    assert "Max retries exceeded" in result.transitions[-1].reason

@pytest.mark.asyncio
async def test_enhanced_workflow_batch_processing():
    """Test batch processing with controlled concurrency"""
    orchestrator = WorkflowOrchestrator()

    async def mock_enrich(state):
        # Simulate some async work
        await asyncio.sleep(0.01)
        state.enriched_data = {"company": f"TestCorp-{state.lead_id}"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.75
        return state

    async def mock_qualify(state):
        state.qualified = True
        return state

    async def mock_outreach_prep(state):
        state.outreach_status = OutreachStatus.PREPARING
        return state

    async def mock_outreach_send(state):
        state.outreach_status = OutreachStatus.SENT
        state.outreach_sent = True
        return state

    # Patch methods
    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score
    orchestrator._handle_qualification = mock_qualify
    orchestrator._handle_outreach_prep = mock_outreach_prep
    orchestrator._handle_outreach_send = mock_outreach_send

    # Create multiple states for batch processing
    states = [
        LeadGraphState(lead_id=f"lead-{i}", project_id="batch-project")
        for i in range(10)
    ]

    # Process batch
    results = await orchestrator.process_batch(states, concurrent_limit=3)

    # Verify all leads processed
    assert len(results) == 10
    completed_count = len([r for r in results if r.current_stage == WorkflowStage.COMPLETED])
    assert completed_count == 10

    # Verify statistics
    stats = orchestrator.get_workflow_statistics(results)
    assert stats["total_leads"] == 10
    assert stats["completed"] == 10
    assert stats["failed"] == 0
    assert stats["success_rate"] == 1.0

@pytest.mark.asyncio
async def test_state_transition_tracking():
    """Test that state transitions are properly tracked"""
    orchestrator = WorkflowOrchestrator()

    # Mock methods to track transitions
    async def mock_enrich(state):
        state.enriched_data = {"test": "data"}
        state.enrichment_status = EnrichmentStatus.COMPLETED
        return state

    async def mock_score(state):
        state.score = 0.4  # Will be rejected
        return state

    orchestrator._handle_enrichment = mock_enrich
    orchestrator._handle_scoring = mock_score

    # Create initial state
    state = LeadGraphState(
        lead_id="test-transitions",
        project_id="test-project"
    )

    # Process the lead
    result = await orchestrator.process_lead(state)

    # Verify transitions were tracked
    assert len(result.transitions) >= 3  # ENRICHMENT -> SCORING -> COMPLETED

    # Check transition details
    first_transition = result.transitions[0]
    assert first_transition.from_stage == WorkflowStage.ENRICHMENT
    assert first_transition.to_stage == WorkflowStage.SCORING
    assert first_transition.timestamp is not None

    last_transition = result.transitions[-1]
    assert last_transition.to_stage == WorkflowStage.COMPLETED
    assert "rejected due to low score" in last_transition.reason.lower()

def test_state_helper_methods():
    """Test the helper methods on LeadGraphState"""
    state = LeadGraphState(lead_id="test", project_id="test")

    # Test retry logic
    assert state.can_retry() is True
    state.retry_count = 3
    assert state.can_retry() is False

    state.max_retries_reached = True
    state.retry_count = 1
    assert state.can_retry() is False

    # Test score-based decisions
    state.score = 0.9
    assert state.should_fast_track() is True
    assert state.needs_ai_review() is False
    assert state.should_reject() is False

    state.score = 0.6
    assert state.should_fast_track() is False
    assert state.needs_ai_review() is True
    assert state.should_reject() is False

    state.score = 0.3
    assert state.should_fast_track() is False
    assert state.needs_ai_review() is False
    assert state.should_reject() is True

if __name__ == "__main__":
    pytest.main([__file__])