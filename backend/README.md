# AI Lead Qualification Platform - Backend

## Overview

FastAPI backend for the AI-first lead intelligence system that enriches raw leads, qualifies them using deterministic rules + AI reasoning, and activates outreach via external tools.

## Architecture

- **FastAPI**: Web framework and API layer
- **Pydantic AI Graph**: Workflow orchestration and decision engine
- **DuckDB**: Ephemeral compute for enrichment and analytics
- **TursoDB**: Persistent state storage
- **External Integrations**: Smartlead for outreach

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app entry
│   ├── core/                # Core configuration
│   ├── api/                 # API endpoints
│   ├── graph/               # Pydantic AI Graph
│   ├── services/            # Business logic services
│   ├── schemas/             # Pydantic models
│   ├── domain/              # Domain models
│   └── utils/               # Utilities
├── jobs/                    # Background jobs
├── migrations/              # Database schema
├── tests/                   # Test suite
└── data/                    # Data files
```

## Setup

### Prerequisites

- Python 3.11+
- TursoDB account and database
- Optional: OpenAI API key, Smartlead API key

### Installation

1. **Clone and navigate to backend directory**
```bash
cd backend
```

2. **Install dependencies**
```bash
pip install -e .
```

3. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your actual configuration
```

4. **Initialize database schema**
```bash
# Run schema migration on your TursoDB instance
# Use your TursoDB client to execute migrations/schema.sql
```

### Development

**Run development server**
```bash
uvicorn app.main:app --reload
```

**Run tests**
```bash
pytest
```

**Code formatting**
```bash
black .
ruff check .
```

## API Endpoints

### Projects
- `POST /api/v1/projects` - Create project
- `GET /api/v1/projects` - List projects
- `GET /api/v1/projects/{id}` - Get project

### Leads
- `POST /api/v1/leads/import` - Import leads from CSV
- `GET /api/v1/leads` - List leads
- `GET /api/v1/leads/{id}` - Get lead

### Enrichment
- `POST /api/v1/enrichment/run` - Run enrichment job
- `GET /api/v1/enrichment/{job_id}` - Get enrichment job status

### Outreach
- `POST /api/v1/outreach/send` - Send outreach
- `GET /api/v1/outreach/events/{project_id}` - Get outreach events

### Webhooks
- `POST /api/v1/webhooks/smartlead` - Smartlead webhook handler

## Configuration

### Environment Variables

- `TURSO_DATABASE_URL` - TursoDB connection URL
- `TURSO_AUTH_TOKEN` - TursoDB authentication token
- `DUCKDB_PATH` - DuckDB file path (default: data/duckdb/main.db)
- `SMARTLEAD_API_KEY` - Smartlead API key (optional)
- `OPENAI_API_KEY` - OpenAI API key (optional)
- `ENVIRONMENT` - Environment (development/production)
- `DEBUG` - Debug mode (true/false)

## Data Flow

1. **Import**: CSV leads imported to TursoDB
2. **Enrich**: Raw leads processed via DuckDB enrichment pipeline
3. **Score**: Leads scored using deterministic rules
4. **Qualify**: AI Graph decides qualification using rules + AI reasoning
5. **Outreach**: Qualified leads sent to Smartlead
6. **Reply**: Incoming replies classified and next actions determined

## AI Graph Workflow

The Pydantic AI Graph orchestrates the entire lead processing workflow:

1. **Load Lead** - Load raw lead data
2. **Enrich Lead** - Join with external data sources
3. **Score Lead** - Calculate score based on enriched data
4. **Decide Qualification** - Use rules + AI to qualify
5. **Prepare Outreach** - Generate personalized messages
6. **Send to Smartlead** - Activate outreach campaign
7. **Process Replies** - Classify replies and decide next actions

## Deployment

### Railway

The app is configured for Railway deployment:

```bash
railway up
```

### Manual Deployment

1. Set production environment variables
2. Run database migrations
3. Start with: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Development Guidelines

- Follow the existing code structure and patterns
- Use type hints for all functions and classes
- Write tests for new functionality
- Use async/await for I/O operations
- Keep business logic in services, not routes
- Use the AI Graph for all workflow orchestration

## Troubleshooting

**Database Connection Issues**
- Verify TursoDB URL and auth token
- Check network connectivity

**DuckDB Issues**
- Ensure data directory exists and is writable
- Check DuckDB file permissions

**External Service Issues**
- Verify API keys for Smartlead/OpenAI
- Check service status and rate limits