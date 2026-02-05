from typing import Dict, Any, List
from .engine import DuckDBEngine
import logging
import json

logger = logging.getLogger(__name__)

class LeadScorer:
    """
    Lead scoring engine using DuckDB for deterministic rule-based scoring
    """

    def __init__(self):
        self.engine = DuckDBEngine()

    async def calculate_score(self, lead_id: str, enriched_data: Dict[str, Any]) -> float:
        """Calculate lead score based on enriched data"""
        try:
            logger.info(f"Calculating score for lead {lead_id}")

            # Create scoring view if not exists
            await self._create_scoring_view()

            # Calculate score using SQL
            query = """
                SELECT
                    lead_id,
                    CASE
                        WHEN email_valid = true THEN 0.3
                        ELSE 0.0
                    END +
                    CASE
                        WHEN company_size IN ('1000-5000', '5000+') THEN 0.25
                        WHEN company_size IN ('100-1000') THEN 0.15
                        ELSE 0.05
                    END +
                    CASE
                        WHEN industry IN ('Technology', 'Software', 'SaaS') THEN 0.2
                        WHEN industry IN ('Finance', 'Healthcare') THEN 0.15
                        ELSE 0.1
                    END +
                    CASE
                        WHEN title LIKE '%Director%' OR title LIKE '%VP%' OR title LIKE '%Manager%' THEN 0.15
                        WHEN title LIKE '%CEO%' OR title LIKE '%CTO%' OR title LIKE '%CMO%' THEN 0.25
                        ELSE 0.05
                    END +
                    CASE
                        WHEN deliverability_score >= 0.8 THEN 0.1
                        WHEN deliverability_score >= 0.6 THEN 0.05
                        ELSE 0.0
                    END as calculated_score
                FROM enrichment.scoring_view
                WHERE lead_id = ?
            """

            result = self.engine.execute_query(query, [lead_id])

            if not result:
                logger.warning(f"No scoring data found for lead {lead_id}")
                return 0.0

            score = result[0]["calculated_score"]
            logger.info(f"Lead {lead_id} scored: {score}")

            # Store score
            await self._store_score(lead_id, score)

            return float(score)

        except Exception as e:
            logger.error(f"Error calculating score for lead {lead_id}: {str(e)}")
            return 0.0

    async def _create_scoring_view(self):
        """Create or update scoring view"""
        try:
            query = """
                CREATE OR REPLACE VIEW enrichment.scoring_view AS
                SELECT
                    el.lead_id,
                    json_extract_string(el.enriched_data, '$.email') as email,
                    json_extract_string(el.enriched_data, '$.first_name') as first_name,
                    json_extract_string(el.enriched_data, '$.last_name') as last_name,
                    json_extract_string(el.enriched_data, '$.company') as company,
                    json_extract_string(el.enriched_data, '$.title') as title,
                    json_extract_string(el.enriched_data, '$.company_size') as company_size,
                    json_extract_string(el.enriched_data, '$.industry') as industry,
                    json_extract_string(el.enriched_data, '$.revenue_range') as revenue_range,
                    json_extract(el.enriched_data, '$.email_valid')::BOOLEAN as email_valid,
                    json_extract(el.enriched_data, '$.deliverability_score')::DOUBLE as deliverability_score,
                    json_extract_string(el.enriched_data, '$.email_risk') as email_risk
                FROM enrichment.enriched_leads el
            """

            self.engine.execute_query(query)

        except Exception as e:
            logger.error(f"Error creating scoring view: {str(e)}")
            raise

    async def _store_score(self, lead_id: str, score: float):
        """Store calculated score"""
        try:
            # Create scores table if not exists
            self.engine.execute_query("""
                CREATE TABLE IF NOT EXISTS enrichment.lead_scores (
                    lead_id VARCHAR PRIMARY KEY,
                    score DOUBLE,
                    calculated_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Store score
            query = """
                INSERT OR REPLACE INTO enrichment.lead_scores
                (lead_id, score)
                VALUES (?, ?)
            """

            self.engine.execute_query(query, [lead_id, score])

        except Exception as e:
            logger.error(f"Error storing score: {str(e)}")
            raise

    async def get_lead_scores(self, project_id: str) -> List[Dict[str, Any]]:
        """Get all lead scores for a project"""
        try:
            query = """
                SELECT
                    ls.lead_id,
                    ls.score,
                    ls.calculated_at,
                    el.project_id
                FROM enrichment.lead_scores ls
                JOIN enrichment.enriched_leads el ON ls.lead_id = el.lead_id
                WHERE el.project_id = ?
                ORDER BY ls.score DESC
            """

            return self.engine.execute_query(query, [project_id])

        except Exception as e:
            logger.error(f"Error getting lead scores: {str(e)}")
            return []