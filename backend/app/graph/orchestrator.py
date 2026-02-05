from typing import Dict, Any, Callable, Awaitable
import asyncio
import logging
from datetime import datetime

from .state import (
    LeadGraphState,
    WorkflowStage,
    ProcessingPath,
    EnrichmentStatus,
    OutreachStatus
)
from .nodes.enrich import enrich_lead
from .nodes.score import score_lead
from .nodes.decide import decide_qualification
from .nodes.outreach import prepare_and_send_outreach, prepare_outreach_payload, send_prepared_outreach
from .nodes.reply import classify_reply, decide_next_action

logger = logging.getLogger(__name__)

class WorkflowOrchestrator:
    """
    Enhanced workflow orchestrator with retry logic, branching paths,
    and centralized decision making for lead processing.
    """

    def __init__(self):
        self.workflow_map: Dict[WorkflowStage, Callable] = {
            WorkflowStage.ENRICHMENT: self._handle_enrichment,
            WorkflowStage.SCORING: self._handle_scoring,
            WorkflowStage.QUALIFICATION: self._handle_qualification,
            WorkflowStage.OUTREACH_PREP: self._handle_outreach_prep,
            WorkflowStage.OUTREACH_SEND: self._handle_outreach_send,
            WorkflowStage.REPLY_PROCESS: self._handle_reply_process,
        }

    async def process_lead(self, state: LeadGraphState) -> LeadGraphState:
        """
        Process a lead through the entire workflow with enhanced error handling
        and intelligent routing based on scores and conditions.
        """
        try:
            if state.started_at is None:
                state.started_at = datetime.utcnow()

            logger.info(f"Starting workflow for lead {state.lead_id}, stage: {state.current_stage}")

            while state.current_stage not in [WorkflowStage.COMPLETED, WorkflowStage.FAILED]:
                stage_handler = self.workflow_map.get(state.current_stage)
                if not stage_handler:
                    raise ValueError(f"No handler found for stage: {state.current_stage}")

                try:
                    state = await stage_handler(state)
                except Exception as e:
                    state = await self._handle_stage_error(state, e)
                    if state.current_stage == WorkflowStage.FAILED:
                        break

            # Calculate total processing time
            if state.completed_at is None:
                state.completed_at = datetime.utcnow()
            if state.started_at:
                state.total_processing_time = (state.completed_at - state.started_at).total_seconds()

            logger.info(f"Workflow completed for lead {state.lead_id} in {state.total_processing_time:.2f}s")
            return state

        except Exception as e:
            logger.error(f"Critical error in workflow for lead {state.lead_id}: {str(e)}")
            state.last_error = str(e)
            state.add_transition(WorkflowStage.FAILED, error=str(e))
            return state

    async def _handle_enrichment(self, state: LeadGraphState) -> LeadGraphState:
        """Handle enrichment with retry logic"""
        logger.info(f"Processing enrichment for lead {state.lead_id}")

        state.enrichment_status = EnrichmentStatus.IN_PROGRESS
        state = await enrich_lead(state)

        if state.enrichment_status == EnrichmentStatus.COMPLETED:
            state.add_transition(WorkflowStage.SCORING, "Enrichment completed successfully")
            return state
        else:
            raise Exception(f"Enrichment failed: {state.last_error}")

    async def _handle_scoring(self, state: LeadGraphState) -> LeadGraphState:
        """Handle scoring and determine processing path"""
        logger.info(f"Processing scoring for lead {state.lead_id}")

        state = await score_lead(state)

        if state.score is not None:
            # Determine processing path based on score
            if state.should_fast_track():
                state.processing_path = ProcessingPath.FAST_TRACK
                state.add_transition(WorkflowStage.QUALIFICATION, "Fast-track path (high score)")
            elif state.needs_ai_review():
                state.processing_path = ProcessingPath.AI_REVIEW
                state.add_transition(WorkflowStage.QUALIFICATION, "AI review path (edge case)")
            elif state.should_reject():
                state.processing_path = ProcessingPath.REJECTED
                state.qualified = False
                state.qualification_reason = "Automatically rejected (low score)"
                state.add_transition(WorkflowStage.COMPLETED, "Lead rejected due to low score")
            else:
                state.add_transition(WorkflowStage.QUALIFICATION, "Standard qualification path")

            return state
        else:
            raise Exception("Scoring failed - no score calculated")

    async def _handle_qualification(self, state: LeadGraphState) -> LeadGraphState:
        """Handle qualification decision with path-specific logic"""
        logger.info(f"Processing qualification for lead {state.lead_id} via {state.processing_path}")

        state = await decide_qualification(state)

        if state.qualified is not None:
            if state.qualified:
                state.add_transition(WorkflowStage.OUTREACH_PREP, f"Qualified via {state.processing_path}")
            else:
                state.add_transition(WorkflowStage.COMPLETED, f"Not qualified via {state.processing_path}")
            return state
        else:
            raise Exception("Qualification failed - no decision reached")

    async def _handle_outreach_prep(self, state: LeadGraphState) -> LeadGraphState:
        """Handle outreach preparation with enhanced payload building and validation"""
        logger.info(f"Preparing outreach for lead {state.lead_id}")

        # Use the enhanced outreach preparation logic
        state = await prepare_outreach_payload(state)

        if state.outreach_status == OutreachStatus.PREPARING:
            state.add_transition(WorkflowStage.OUTREACH_SEND, "Outreach prepared successfully")
        else:
            raise Exception(f"Outreach preparation failed: {state.last_error}")

        return state

    async def _handle_outreach_send(self, state: LeadGraphState) -> LeadGraphState:
        """Handle outreach sending with enhanced error handling and state management"""
        logger.info(f"Sending outreach for lead {state.lead_id}")

        # Check if payload is already prepared
        if state.outreach_payload and state.outreach_status == OutreachStatus.PREPARING:
            # Send prepared outreach
            state = await send_prepared_outreach(state)
        else:
            # Prepare and send in one step (fallback)
            state = await prepare_and_send_outreach(state)

        if state.outreach_sent and state.outreach_status == OutreachStatus.SENT:
            state.add_transition(
                WorkflowStage.COMPLETED,
                f"Outreach sent successfully to campaign {state.smartlead_campaign_id}"
            )
        else:
            raise Exception(f"Failed to send outreach: {state.last_error}")

        return state

    async def _handle_reply_process(self, state: LeadGraphState) -> LeadGraphState:
        """Handle incoming reply processing"""
        logger.info(f"Processing reply for lead {state.lead_id}")

        # Classify the reply
        state = await classify_reply(state)

        # Decide next action
        state = await decide_next_action(state)

        state.add_transition(WorkflowStage.COMPLETED, f"Reply processed, next action: {state.next_action}")
        return state

    async def _handle_stage_error(self, state: LeadGraphState, error: Exception) -> LeadGraphState:
        """
        Handle errors with intelligent retry logic and fallback strategies
        """
        error_msg = str(error)
        logger.warning(f"Error in stage {state.current_stage} for lead {state.lead_id}: {error_msg}")

        state.last_error = error_msg
        state.retry_count += 1

        # Check if we can retry
        if state.can_retry():
            logger.info(f"Retrying stage {state.current_stage} for lead {state.lead_id} (attempt {state.retry_count})")

            # Exponential backoff delay
            delay = state.retry_config.base_delay_seconds * (state.retry_config.backoff_multiplier ** (state.retry_count - 1))
            await asyncio.sleep(delay)

            state.add_transition(state.current_stage, f"Retry attempt {state.retry_count}", error_msg)
            return state
        else:
            # Max retries reached
            logger.error(f"Max retries reached for lead {state.lead_id} at stage {state.current_stage}")
            state.max_retries_reached = True
            state.add_transition(WorkflowStage.FAILED, "Max retries exceeded", error_msg)
            return state

    async def process_batch(self, states: list[LeadGraphState], concurrent_limit: int = 10) -> list[LeadGraphState]:
        """
        Process multiple leads concurrently with controlled concurrency
        """
        semaphore = asyncio.Semaphore(concurrent_limit)

        async def process_with_semaphore(state: LeadGraphState) -> LeadGraphState:
            async with semaphore:
                return await self.process_lead(state)

        tasks = [process_with_semaphore(state) for state in states]
        return await asyncio.gather(*tasks, return_exceptions=False)

    def get_workflow_statistics(self, states: list[LeadGraphState]) -> Dict[str, Any]:
        """
        Generate workflow statistics for monitoring and optimization
        """
        total_leads = len(states)
        completed = len([s for s in states if s.current_stage == WorkflowStage.COMPLETED])
        failed = len([s for s in states if s.current_stage == WorkflowStage.FAILED])

        avg_processing_time = 0
        if total_leads > 0:
            processing_times = [s.total_processing_time for s in states if s.total_processing_time]
            if processing_times:
                avg_processing_time = sum(processing_times) / len(processing_times)

        path_distribution = {}
        for path in ProcessingPath:
            count = len([s for s in states if s.processing_path == path])
            path_distribution[path.value] = count

        return {
            "total_leads": total_leads,
            "completed": completed,
            "failed": failed,
            "success_rate": completed / total_leads if total_leads > 0 else 0,
            "avg_processing_time_seconds": avg_processing_time,
            "processing_path_distribution": path_distribution
        }