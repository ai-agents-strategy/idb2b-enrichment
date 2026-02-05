#!/usr/bin/env python3
"""
Test Phase 2 - Lead Scoring & Qualification End-to-End

This test validates that:
1. Rule-based scoring works with enriched lead data
2. Threshold qualification system works properly
3. Score persistence to snapshots functions correctly
4. AI Graph integration processes leads through the full workflow
"""

import asyncio
import json
import logging
from typing import Dict, Any

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_domain_scoring():
    """Test domain-based scoring logic"""
    logger.info("=== Testing Domain-Based Scoring ===")

    from app.domain.scoring import LeadScorer

    scorer = LeadScorer()

    # Test data - high score lead
    high_score_data = {
        "email": "cto@techcorp.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "company": "TechCorp",
        "title": "Chief Technology Officer",
        "email_valid": True,
        "company_size": "5000+",
        "industry": "Technology",
        "deliverability_score": 0.9
    }

    # Test data - low score lead
    low_score_data = {
        "email": "intern@startup.com",
        "first_name": "John",
        "last_name": "Smith",
        "company": "StartupCorp",
        "title": "Intern",
        "email_valid": True,
        "company_size": "1-10",
        "industry": "Other",
        "deliverability_score": 0.3
    }

    high_score = scorer.calculate_score(high_score_data)
    low_score = scorer.calculate_score(low_score_data)

    logger.info(f"High score lead: {high_score}")
    logger.info(f"Low score lead: {low_score}")

    # Get breakdown
    breakdown = scorer.get_score_breakdown(high_score_data)
    logger.info(f"Score breakdown: {breakdown}")

    assert high_score > low_score, f"High score lead ({high_score}) should score higher than low score lead ({low_score})"
    assert high_score > 0.5, f"High score lead should be above qualification threshold"
    assert low_score < 0.5, f"Low score lead should be below qualification threshold"

    logger.info("✅ Domain-based scoring test passed")

async def test_duckdb_scoring():
    """Test DuckDB-based scoring engine"""
    logger.info("=== Testing DuckDB-Based Scoring ===")

    from app.services.duckdb.scoring import LeadScorer
    from app.services.duckdb.engine import DuckDBEngine
    from app.utils.ids import generate_id

    scorer = LeadScorer()
    engine = DuckDBEngine()
    await engine.initialize()  # Initialize DuckDB connection

    # Setup test lead in DuckDB
    lead_id = generate_id()
    project_id = generate_id()

    # Create enriched lead data
    enriched_data = {
        "email": "director@enterprise.com",
        "first_name": "Alice",
        "last_name": "Johnson",
        "company": "Enterprise Corp",
        "title": "Director of Engineering",
        "company_size": "1000-5000",
        "industry": "Technology",
        "email_valid": True,
        "deliverability_score": 0.85
    }

    # Insert test data into enriched_leads table
    try:
        engine.execute_query("""
            CREATE TABLE IF NOT EXISTS enrichment.enriched_leads (
                lead_id VARCHAR PRIMARY KEY,
                project_id VARCHAR,
                enriched_data JSON,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)

        engine.execute_query("""
            INSERT OR REPLACE INTO enrichment.enriched_leads
            (lead_id, project_id, enriched_data)
            VALUES (?, ?, ?)
        """, [lead_id, project_id, json.dumps(enriched_data)])

        # Calculate score
        score = await scorer.calculate_score(lead_id, enriched_data)

        logger.info(f"DuckDB calculated score: {score}")

        # Verify score was stored
        stored_scores = await scorer.get_lead_scores(project_id)
        logger.info(f"Stored scores: {stored_scores}")

        assert score > 0.0, "Score should be calculated"
        assert score <= 1.0, "Score should not exceed 1.0"
        assert len(stored_scores) > 0, "Score should be stored"

        logger.info("✅ DuckDB-based scoring test passed")

    except Exception as e:
        logger.error(f"DuckDB scoring test failed: {str(e)}")
        raise

async def test_qualification_logic():
    """Test qualification decision logic"""
    logger.info("=== Testing Qualification Logic ===")

    from app.graph.nodes.decide import decide_qualification
    from app.graph.state import LeadGraphState, EnrichmentStatus
    from app.utils.ids import generate_id

    # Test high score lead (should qualify)
    high_score_state = LeadGraphState(
        lead_id=generate_id(),
        project_id=generate_id(),
        score=0.8,  # Above 0.7 threshold
        enriched_data={"title": "CEO", "company": "TechCorp"},
        enrichment_status=EnrichmentStatus.COMPLETED
    )

    # Test medium score lead (AI decision zone)
    medium_score_state = LeadGraphState(
        lead_id=generate_id(),
        project_id=generate_id(),
        score=0.6,  # Between 0.5 and 0.7
        enriched_data={"title": "Manager", "company": "StartupCorp"},
        enrichment_status=EnrichmentStatus.COMPLETED
    )

    # Test low score lead (should not qualify)
    low_score_state = LeadGraphState(
        lead_id=generate_id(),
        project_id=generate_id(),
        score=0.3,  # Below 0.5
        enriched_data={"title": "Intern", "company": "SmallCorp"},
        enrichment_status=EnrichmentStatus.COMPLETED
    )

    # Test qualification decisions
    high_result = await decide_qualification(high_score_state)
    medium_result = await decide_qualification(medium_score_state)
    low_result = await decide_qualification(low_score_state)

    logger.info(f"High score qualified: {high_result.qualified}")
    logger.info(f"Medium score qualified: {medium_result.qualified}")
    logger.info(f"Low score qualified: {low_result.qualified}")

    assert high_result.qualified == True, "High score lead should be qualified"
    assert low_result.qualified == False, "Low score lead should not be qualified"
    # Medium score is AI-dependent, so we just check it's a boolean
    assert isinstance(medium_result.qualified, bool), "Medium score should have boolean qualification"

    logger.info("✅ Qualification logic test passed")

async def test_end_to_end_workflow():
    """Test complete lead processing workflow"""
    logger.info("=== Testing End-to-End Workflow ===")

    from app.graph.graph import AIGraph
    from app.services.turso.client import TursoClient
    from app.services.turso.repositories.leads import LeadRepository
    from app.services.duckdb.engine import DuckDBEngine
    from app.services.duckdb.loader import DataLoader
    from app.utils.ids import generate_id
    import tempfile
    import csv
    import os

    # Initialize services
    turso_client = TursoClient()
    await turso_client.initialize()
    repository = LeadRepository(turso_client)

    # Create test project
    project_id = generate_id()
    await turso_client.execute_query("""
        INSERT INTO projects (id, name, created_at)
        VALUES (?, 'Test Project', datetime('now'))
    """, [project_id])

    # Create test CSV data
    test_leads = [
        {"email": "ceo@bigcorp.com", "first_name": "John", "last_name": "CEO", "company": "BigCorp", "title": "Chief Executive Officer"},
        {"email": "manager@midcorp.com", "first_name": "Jane", "last_name": "Manager", "company": "MidCorp", "title": "Engineering Manager"},
        {"email": "intern@smallcorp.com", "first_name": "Bob", "last_name": "Intern", "company": "SmallCorp", "title": "Intern"}
    ]

    # Write test CSV
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        writer = csv.DictWriter(f, fieldnames=["email", "first_name", "last_name", "company", "title"])
        writer.writeheader()
        writer.writerows(test_leads)
        csv_path = f.name

    try:
        # Import leads
        from fastapi import UploadFile
        with open(csv_path, 'rb') as f:
            upload_file = UploadFile(filename="test.csv", file=f)
            import_result = await repository.import_leads_from_csv(project_id, upload_file)

        logger.info(f"Imported {import_result.leads_imported} leads")

        # Initialize DuckDB and load enrichment sources
        duckdb_engine = DuckDBEngine()
        await duckdb_engine.initialize()
        loader = DataLoader(duckdb_engine)
        await loader.load_enrichment_sources()

        # Process enrichment for the project
        job_id = generate_id()
        await turso_client.execute_query("""
            INSERT INTO enrichment_jobs (id, project_id, status, created_at)
            VALUES (?, ?, 'pending', datetime('now'))
        """, [job_id])

        # Run the complete enrichment workflow
        await AIGraph.process_enrichment(job_id, project_id)

        # Verify results
        leads_after = await repository.list_leads(project_id)
        logger.info(f"Processed {len(leads_after)} leads")

        qualified_count = sum(1 for lead in leads_after if lead.qualified)
        scored_count = sum(1 for lead in leads_after if lead.score is not None)

        logger.info(f"Leads with scores: {scored_count}/{len(leads_after)}")
        logger.info(f"Qualified leads: {qualified_count}/{len(leads_after)}")

        # Verify snapshots were created
        snapshots = await turso_client.fetch_all("""
            SELECT ls.*, l.email
            FROM lead_snapshots ls
            JOIN leads l ON ls.lead_id = l.id
            WHERE l.project_id = ?
        """, [project_id])

        logger.info(f"Lead snapshots created: {len(snapshots)}")

        # Print detailed results
        for lead in leads_after:
            logger.info(f"Lead {lead.email}: score={lead.score}, qualified={lead.qualified}")

        assert len(leads_after) == 3, "Should have 3 processed leads"
        assert scored_count > 0, "At least some leads should have scores"
        assert len(snapshots) > 0, "Snapshots should be created for processed leads"

        logger.info("✅ End-to-end workflow test passed")

    finally:
        # Cleanup
        os.unlink(csv_path)

async def main():
    """Run all Phase 2 tests"""
    logger.info("🚀 Starting Phase 2 - Lead Scoring & Qualification Tests")

    try:
        await test_domain_scoring()
        await test_duckdb_scoring()
        await test_qualification_logic()
        await test_end_to_end_workflow()

        logger.info("🎉 All Phase 2 tests passed! Scoring and qualification system is working correctly.")

    except Exception as e:
        logger.error(f"❌ Phase 2 test failed: {str(e)}")
        raise

if __name__ == "__main__":
    asyncio.run(main())