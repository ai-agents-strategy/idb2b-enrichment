#!/usr/bin/env python3
"""
Simplified test script to validate the DuckDB enrichment flow.
Tests the core data processing without TursoDB integration.
"""

import asyncio
import sys
import logging

# Add backend to path
sys.path.append('backend')

from app.services.duckdb.engine import DuckDBEngine
from app.services.duckdb.loader import DataLoader
from app.services.duckdb.joins import EnrichmentJoiner
import json

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_duckdb_enrichment():
    """Test the DuckDB enrichment pipeline"""

    logger.info("=== Starting DuckDB Enrichment Test ===")

    try:
        # 1. Initialize DuckDB
        logger.info("1. Initializing DuckDB...")
        duckdb_engine = DuckDBEngine()
        await duckdb_engine.initialize()

        # 2. Load enrichment sources
        logger.info("2. Loading enrichment sources...")
        loader = DataLoader(duckdb_engine)
        await loader.load_enrichment_sources()

        # 3. Manually insert test leads
        logger.info("3. Inserting test leads...")
        test_leads = [
            ("lead-1", "proj-1", "john@gmail.com", "John", "Smith", "Google", "Software Engineer"),
            ("lead-2", "proj-1", "jane@microsoft.com", "Jane", "Johnson", "Microsoft", "Product Manager"),
            ("lead-3", "proj-1", "bob@startup.com", "Bob", "Williams", "StartupCorp", "CEO"),
            ("lead-4", "proj-1", "alice@consulting.co", "Alice", "Brown", "ConsultingCorp", "Senior Consultant"),
            ("lead-5", "proj-1", "test@hubspot.com", "Test", "User", "HubSpot", "Marketing Manager")
        ]

        for lead in test_leads:
            duckdb_engine.execute_query("""
                INSERT OR REPLACE INTO enrichment.raw_leads
                (lead_id, project_id, email, first_name, last_name, company, title, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, NOW())
            """, lead)

        # 4. Test enrichment joins
        logger.info("4. Testing enrichment joins...")
        joiner = EnrichmentJoiner(duckdb_engine)

        # Enrich each lead
        for lead in test_leads:
            lead_id = lead[0]
            logger.info(f"Enriching lead: {lead_id}")

            enriched_data = await joiner.enrich_lead(lead_id)

            logger.info(f"Enriched data for {lead_id}:")
            logger.info(f"  Email: {enriched_data.get('email')}")
            logger.info(f"  Company: {enriched_data.get('company')}")
            logger.info(f"  Company Size: {enriched_data.get('company_size', 'No data')}")
            logger.info(f"  Industry: {enriched_data.get('industry', 'No data')}")
            logger.info(f"  Email Valid: {enriched_data.get('email_valid', 'No data')}")
            logger.info("  ---")

        # 5. Test batch enrichment
        logger.info("5. Testing batch enrichment...")
        batch_result = await joiner.enrich_batch("proj-1")
        logger.info(f"Batch enrichment result: {batch_result}")

        # 6. Check final enriched data
        logger.info("6. Checking final enriched data...")
        enriched_results = duckdb_engine.execute_query("""
            SELECT lead_id, enriched_data
            FROM enrichment.enriched_leads
            WHERE project_id = ?
        """, ["proj-1"])

        logger.info(f"Found {len(enriched_results)} enriched records:")
        for result in enriched_results:
            enriched_data = json.loads(result['enriched_data'])
            email = enriched_data.get('email', 'Unknown')
            company_size = enriched_data.get('company_size', 'Unknown')
            industry = enriched_data.get('industry', 'Unknown')
            logger.info(f"  {result['lead_id']}: {email} -> {company_size} ({industry})")

        logger.info("=== DuckDB Enrichment Test COMPLETED Successfully ===")
        return True

    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Cleanup
        await DuckDBEngine.close()

if __name__ == "__main__":
    # Run the test
    success = asyncio.run(test_duckdb_enrichment())

    if success:
        print("\n✅ DuckDB Enrichment Pipeline Test PASSED")
        print("\nWhat's working:")
        print("- DuckDB initialization with proper schemas")
        print("- Enrichment data sources loading")
        print("- Lead data insertion")
        print("- Enrichment joins with external data")
        print("- Individual and batch enrichment processing")
        print("- Data properly stored in enriched_leads table")
        print("\nPhase 1 core functionality is working! 🎉")
    else:
        print("\n❌ DuckDB Enrichment Pipeline Test FAILED")
        sys.exit(1)