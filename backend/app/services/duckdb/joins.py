from typing import Dict, Any, Optional
from .engine import DuckDBEngine
import logging
import json

logger = logging.getLogger(__name__)

class EnrichmentJoiner:
    """
    Performs enrichment joins using DuckDB
    """

    def __init__(self, engine: DuckDBEngine):
        self.engine = engine

    async def enrich_lead(self, lead_id: str) -> Dict[str, Any]:
        """Enrich a single lead with external data"""
        try:
            logger.info(f"Enriching lead {lead_id}")

            # Main enrichment query - joins raw lead with enrichment sources
            query = """
                SELECT
                    rl.*,
                    cd.company_size,
                    cd.industry,
                    cd.revenue_range,
                    cd.technology_stack,
                    cd.founded_year,
                    cd.headquarters,
                    ev.is_valid as email_valid,
                    ev.deliverability_score,
                    ev.risk_level as email_risk,
                    ev.domain_reputation
                FROM enrichment.raw_leads rl
                LEFT JOIN enrichment.company_data cd
                    ON LOWER(SPLIT_PART(rl.email, '@', 2)) = LOWER(cd.domain)
                LEFT JOIN enrichment.email_validation ev
                    ON LOWER(rl.email) = LOWER(ev.email)
                WHERE rl.lead_id = ?
            """

            results = self.engine.execute_query(query, [lead_id])

            if not results:
                raise ValueError(f"Lead {lead_id} not found")

            enriched_data = results[0]

            # Store enriched result
            await self._store_enriched_lead(lead_id, enriched_data)

            logger.info(f"Successfully enriched lead {lead_id}")
            return enriched_data

        except Exception as e:
            logger.error(f"Error enriching lead {lead_id}: {str(e)}")
            raise

    async def _store_enriched_lead(self, lead_id: str, enriched_data: Dict[str, Any]) -> None:
        """Store enriched lead data"""
        try:
            # Convert to JSON for storage
            enriched_json = json.dumps(enriched_data, default=str)

            query = """
                INSERT OR REPLACE INTO enrichment.enriched_leads
                (lead_id, project_id, enriched_data)
                VALUES (?, ?, ?)
            """

            self.engine.execute_query(query, [
                lead_id,
                enriched_data.get("project_id"),
                enriched_json
            ])

        except Exception as e:
            logger.error(f"Error storing enriched lead: {str(e)}")
            raise

    async def enrich_batch(self, project_id: str) -> Dict[str, Any]:
        """Enrich all leads in a project"""
        try:
            logger.info(f"Batch enriching project {project_id}")

            # Batch enrichment query
            query = """
                INSERT OR REPLACE INTO enrichment.enriched_leads
                (lead_id, project_id, enriched_data)
                SELECT
                    rl.lead_id,
                    rl.project_id,
                    to_json(struct_pack(
                        lead_id := rl.lead_id,
                        email := rl.email,
                        first_name := rl.first_name,
                        last_name := rl.last_name,
                        company := rl.company,
                        title := rl.title,
                        company_size := cd.company_size,
                        industry := cd.industry,
                        revenue_range := cd.revenue_range,
                        technology_stack := cd.technology_stack,
                        founded_year := cd.founded_year,
                        headquarters := cd.headquarters,
                        email_valid := ev.is_valid,
                        deliverability_score := ev.deliverability_score,
                        email_risk := ev.risk_level,
                        domain_reputation := ev.domain_reputation
                    )) as enriched_data
                FROM enrichment.raw_leads rl
                LEFT JOIN enrichment.company_data cd
                    ON LOWER(SPLIT_PART(rl.email, '@', 2)) = LOWER(cd.domain)
                LEFT JOIN enrichment.email_validation ev
                    ON LOWER(rl.email) = LOWER(ev.email)
                WHERE rl.project_id = ?
            """

            self.engine.execute_query(query, [project_id])

            # Count enriched leads
            count_query = """
                SELECT COUNT(*) as count
                FROM enrichment.enriched_leads
                WHERE project_id = ?
            """
            result = self.engine.execute_query(count_query, [project_id])
            count = result[0]["count"]

            logger.info(f"Batch enriched {count} leads for project {project_id}")
            return {"project_id": project_id, "enriched_count": count}

        except Exception as e:
            logger.error(f"Error in batch enrichment: {str(e)}")
            raise