#!/usr/bin/env python3

import asyncio
import sys
import logging
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.graph.graph import AIGraph
from app.core.logging import setup_logging
from app.services.turso.client import TursoClient

logger = setup_logging()

async def process_reply_job(lead_id: str, reply_content: str, reply_type: str):
    """Process reply job"""
    try:
        logger.info(f"Processing reply for lead {lead_id}")

        # Initialize services
        await TursoClient.initialize()

        # Process reply via AI Graph
        result = await AIGraph.process_reply(lead_id, reply_content, reply_type)

        logger.info(f"Completed reply processing for lead {lead_id}: {result.next_action}")

    except Exception as e:
        logger.error(f"Error processing reply for lead {lead_id}: {str(e)}")
        raise

    finally:
        # Cleanup
        await TursoClient.close()

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python process_reply.py <lead_id> <reply_content> <reply_type>")
        sys.exit(1)

    lead_id = sys.argv[1]
    reply_content = sys.argv[2]
    reply_type = sys.argv[3]

    asyncio.run(process_reply_job(lead_id, reply_content, reply_type))