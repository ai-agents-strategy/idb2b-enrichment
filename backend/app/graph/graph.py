from typing import List
import logging
import asyncio
from datetime import datetime

from .state import LeadGraphState, EnrichmentStatus, OutreachStatus, WorkflowStage
from .orchestrator import WorkflowOrchestrator

logger = logging.getLogger(__name__)

class AIGraph:
    """
    Main AI Graph orchestrator for lead processing workflow.
    Enhanced with centralized decision logic, retry mechanisms, and branching paths.
    """

    def __init__(self):
        self.orchestrator = WorkflowOrchestrator()

    @staticmethod
    async def process_enrichment(job_id: str, project_id: str):
        """Process enrichment for all leads in a project"""
        try:
            logger.info(f"Starting enrichment job {job_id} for project {project_id}")

            from app.services.turso.client import TursoClient
            from app.services.turso.repositories.leads import LeadRepository
            from app.services.duckdb.engine import DuckDBEngine
            from app.services.duckdb.loader import DataLoader
            from app.services.duckdb.joins import EnrichmentJoiner

            # Initialize services
            turso_client = TursoClient()
            await turso_client.initialize()
            repository = LeadRepository(turso_client)

            # Initialize DuckDB and load enrichment sources
            duckdb_engine = DuckDBEngine()
            await duckdb_engine.initialize()
            loader = DataLoader(duckdb_engine)
            await loader.load_enrichment_sources()

            # Get leads from project
            leads = await repository.list_leads(project_id, limit=1000)
            logger.info(f"Found {len(leads)} leads to process for project {project_id}")

            processed_count = 0
            failed_count = 0

            # Create orchestrator instance for batch processing
            orchestrator = WorkflowOrchestrator()

            # Create states for all leads
            lead_states = [
                LeadGraphState(
                    lead_id=lead.id,
                    project_id=project_id,
                    started_at=datetime.utcnow()
                )
                for lead in leads
            ]

            # Process leads in parallel with controlled concurrency
            try:
                processed_states = await orchestrator.process_batch(lead_states, concurrent_limit=5)

                # Update leads in TursoDB with results
                for state in processed_states:
                    try:
                        if state.current_stage == WorkflowStage.COMPLETED:
                            # Create lead snapshot with enriched data
                            await repository.create_lead_snapshot(
                                state.lead_id,
                                {
                                    "enriched_data": state.enriched_data or {},
                                    "score": state.score or 0.0,
                                    "score_breakdown": state.score_breakdown or {},
                                    "qualified": state.qualified or False,
                                    "qualification_reason": state.qualification_reason,
                                    "processing_path": state.processing_path.value,
                                    "total_processing_time": state.total_processing_time,
                                    "transitions": [t.dict() for t in state.transitions]
                                }
                            )
                            processed_count += 1
                        else:
                            failed_count += 1
                            logger.warning(f"Failed to process lead {state.lead_id}: {state.last_error}")

                    except Exception as e:
                        failed_count += 1
                        logger.error(f"Error updating lead {state.lead_id}: {str(e)}")

                # Log workflow statistics
                stats = orchestrator.get_workflow_statistics(processed_states)
                logger.info(f"Workflow statistics: {stats}")

            except Exception as e:
                failed_count = len(leads)
                logger.error(f"Error in batch processing: {str(e)}")

            # Update enrichment job status
            await turso_client.execute_query("""
                UPDATE enrichment_jobs
                SET status = 'completed', completed_at = datetime('now')
                WHERE id = ?
            """, [job_id])

            logger.info(f"Completed enrichment job {job_id}: {processed_count} processed, {failed_count} failed")

        except Exception as e:
            # Mark job as failed
            try:
                await turso_client.execute_query("""
                    UPDATE enrichment_jobs
                    SET status = 'failed', completed_at = datetime('now')
                    WHERE id = ?
                """, [job_id])
            except:
                pass

            logger.error(f"Error in enrichment job {job_id}: {str(e)}")
            raise

    @staticmethod
    async def process_lead_enrichment(lead_id: str, project_id: str) -> LeadGraphState:
        """Process a single lead through the enhanced workflow with orchestrator"""
        orchestrator = WorkflowOrchestrator()

        state = LeadGraphState(
            lead_id=lead_id,
            project_id=project_id,
            started_at=datetime.utcnow()
        )

        try:
            return await orchestrator.process_lead(state)
        except Exception as e:
            logger.error(f"Error processing lead {lead_id}: {str(e)}")
            state.last_error = str(e)
            state.add_transition(WorkflowStage.FAILED, error=str(e))
            return state

    @staticmethod
    async def process_outreach(
        project_id: str,
        lead_ids: List[str],
        campaign_id: str = None,
        batch_size: int = 10
    ):
        """Process outreach for qualified leads with enhanced orchestration and campaign management"""
        try:
            logger.info(f"Starting enhanced outreach for {len(lead_ids)} leads in project {project_id}")

            # Import services
            from app.services.turso.client import TursoClient
            from app.services.turso.repositories.leads import LeadRepository
            from app.services.outreach.smartlead import SmartleadService
            from app.services.outreach.payload import OutreachPayloadBuilder

            # Initialize services
            turso_client = TursoClient()
            await turso_client.initialize()
            lead_repository = LeadRepository(turso_client)
            smartlead_service = SmartleadService()
            payload_builder = OutreachPayloadBuilder()

            # Validate Smartlead connection
            health_check = await smartlead_service.health_check()
            if not health_check["healthy"]:
                raise Exception(f"Smartlead API not accessible: {health_check['error']}")

            # Get lead snapshots with enriched data
            leads_data = []
            for lead_id in lead_ids:
                try:
                    snapshot = await lead_repository.get_lead_snapshot(lead_id)
                    if snapshot and snapshot.get("qualified"):
                        leads_data.append(snapshot)
                    else:
                        logger.warning(f"Lead {lead_id} not qualified or no snapshot found")
                except Exception as e:
                    logger.error(f"Failed to get snapshot for lead {lead_id}: {str(e)}")

            if not leads_data:
                logger.warning("No qualified leads found with snapshots")
                return {
                    "success": True,
                    "total_leads": len(lead_ids),
                    "processed": 0,
                    "failed": len(lead_ids),
                    "message": "No qualified leads found"
                }

            logger.info(f"Found {len(leads_data)} qualified leads with snapshots")

            # Create states for qualified leads
            qualified_states = []
            for snapshot in leads_data:
                state = LeadGraphState(
                    lead_id=snapshot["lead_id"],
                    project_id=project_id,
                    qualified=snapshot.get("qualified", True),
                    enriched_data=snapshot.get("enriched_data", {}),
                    score=snapshot.get("score", 0.0),
                    score_breakdown=snapshot.get("score_breakdown", {}),
                    qualification_reason=snapshot.get("qualification_reason", ""),
                    processing_path=snapshot.get("processing_path", "standard"),
                    current_stage=WorkflowStage.OUTREACH_PREP,
                    started_at=datetime.utcnow()
                )
                if campaign_id:
                    setattr(state, 'target_campaign_id', campaign_id)
                qualified_states.append(state)

            # Process outreach in controlled batches
            orchestrator = WorkflowOrchestrator()
            all_results = []

            for i in range(0, len(qualified_states), batch_size):
                batch = qualified_states[i:i + batch_size]
                logger.info(f"Processing outreach batch {i//batch_size + 1} with {len(batch)} leads")

                try:
                    batch_results = await orchestrator.process_batch(batch, concurrent_limit=3)
                    all_results.extend(batch_results)

                    # Small delay between batches to respect rate limits
                    if i + batch_size < len(qualified_states):
                        await asyncio.sleep(2)

                except Exception as e:
                    logger.error(f"Error processing batch {i//batch_size + 1}: {str(e)}")
                    # Continue with next batch
                    continue

            # Analyze results
            successful = len([s for s in all_results if s.current_stage == WorkflowStage.COMPLETED])
            failed = len([s for s in all_results if s.current_stage == WorkflowStage.FAILED])

            # Update lead snapshots with outreach status
            for state in all_results:
                try:
                    if state.outreach_sent:
                        await lead_repository.update_lead_snapshot(
                            state.lead_id,
                            {
                                "outreach_sent": True,
                                "outreach_status": state.outreach_status.value,
                                "smartlead_campaign_id": state.smartlead_campaign_id,
                                "outreach_payload": state.outreach_payload,
                                "outreach_sent_at": datetime.utcnow().isoformat()
                            }
                        )
                except Exception as e:
                    logger.error(f"Failed to update snapshot for lead {state.lead_id}: {str(e)}")

            result = {
                "success": True,
                "total_leads": len(lead_ids),
                "qualified_leads": len(qualified_states),
                "processed": successful,
                "failed": failed,
                "campaign_id": campaign_id,
                "success_rate": successful / len(qualified_states) if qualified_states else 0
            }

            logger.info(f"Outreach process completed: {result}")
            return result

        except Exception as e:
            logger.error(f"Error in outreach process: {str(e)}")
            raise

    @staticmethod
    async def process_reply(lead_id: str, reply_content: str, reply_type: str):
        """Process incoming reply with enhanced orchestration"""
        try:
            logger.info(f"Processing reply for lead {lead_id}")

            orchestrator = WorkflowOrchestrator()

            state = LeadGraphState(
                lead_id=lead_id,
                project_id="",  # Would be loaded from DB in real implementation
                reply_content=reply_content,
                current_stage=WorkflowStage.REPLY_PROCESS,
                started_at=datetime.utcnow()
            )

            # Process reply through orchestrator
            result_state = await orchestrator.process_lead(state)

            logger.info(f"Reply processed for lead {lead_id}, next action: {result_state.next_action}")
            return result_state

        except Exception as e:
            logger.error(f"Error processing reply for lead {lead_id}: {str(e)}")
            raise