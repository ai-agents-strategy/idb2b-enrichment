backend/
├── app/
│   ├── main.py                # FastAPI app entry
│   ├── core/
│   │   ├── config.py          # env, settings
│   │   ├── logging.py
│   │   └── lifecycle.py       # startup / shutdown
│   │
│   ├── api/
│   │   ├── deps.py            # common dependencies
│   │   └── v1/
│   │       ├── router.py
│   │       ├── projects.py
│   │       ├── leads.py
│   │       ├── enrichment.py
│   │       ├── outreach.py
│   │       └── webhooks.py
│   │
│   ├── graph/                 # 🧠 Pydantic AI Graph
│   │   ├── __init__.py
│   │   ├── state.py           # Graph state models
│   │   ├── graph.py           # Graph definition
│   │   └── nodes/
│   │       ├── enrich.py
│   │       ├── score.py
│   │       ├── decide.py
│   │       ├── outreach.py
│   │       └── reply.py
│   │
│   ├── services/
│   │   ├── duckdb/
│   │   │   ├── engine.py      # DuckDB connection mgmt
│   │   │   ├── loader.py
│   │   │   ├── joins.py
│   │   │   └── scoring.py
│   │   │
│   │   ├── turso/
│   │   │   ├── client.py
│   │   │   └── repositories/
│   │   │       ├── projects.py
│   │   │       ├── leads.py
│   │   │       └── outreach.py
│   │   │
│   │   ├── outreach/
│   │   │   └── smartlead.py
│   │   │
│   │   └── ai/
│   │       ├── llm.py
│   │       └── classifiers.py
│   │
│   ├── schemas/               # Pydantic request/response
│   │   ├── projects.py
│   │   ├── leads.py
│   │   ├── enrichment.py
│   │   └── outreach.py
│   │
│   ├── domain/                # business concepts (optional but clean)
│   │   ├── lead.py
│   │   ├── project.py
│   │   └── scoring.py
│   │
│   └── utils/
│       ├── ids.py
│       ├── time.py
│       └── errors.py
│
├── jobs/                      # background / async jobs
│   ├── run_enrichment.py
│   └── process_reply.py
│
├── migrations/
│   └── schema.sql             # TursoDB schema
│
├── data/
│   └── duckdb/
│       └── .gitkeep           # DuckDB files live here
│
├── tests/
│   ├── api/
│   ├── graph/
│   └── services/
│
├── pyproject.toml
├── railway.json
└── README.md
