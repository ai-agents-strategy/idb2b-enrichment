-- TursoDB Schema for AI Lead Qualification Platform

-- Users table (for future multi-tenant support)
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    name TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Projects table
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    created_by TEXT NOT NULL,
    status TEXT DEFAULT 'active',
    qualification_threshold REAL DEFAULT 0.5,
    auto_outreach_enabled BOOLEAN DEFAULT FALSE,
    smartlead_campaign_id TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Leads table (raw metadata only)
CREATE TABLE IF NOT EXISTS leads (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    email TEXT NOT NULL,
    first_name TEXT,
    last_name TEXT,
    company TEXT,
    title TEXT,
    raw_data TEXT, -- JSON string of original CSV data

    -- Enrichment results
    score REAL,
    qualified BOOLEAN,
    enrichment_status TEXT DEFAULT 'pending',

    -- Outreach status
    outreach_status TEXT DEFAULT 'not_sent',
    smartlead_campaign_id TEXT,
    last_outreach_at DATETIME,

    -- Reply tracking
    reply_count INTEGER DEFAULT 0,
    last_reply_at DATETIME,
    last_reply_type TEXT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (project_id) REFERENCES projects (id),
    UNIQUE(project_id, email)
);

-- Enrichment jobs table
CREATE TABLE IF NOT EXISTS enrichment_jobs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    status TEXT DEFAULT 'pending', -- pending, running, completed, failed
    leads_processed INTEGER DEFAULT 0,
    leads_enriched INTEGER DEFAULT 0,
    errors TEXT, -- JSON array of errors
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME,

    FOREIGN KEY (project_id) REFERENCES projects (id)
);

-- Lead snapshots (final enriched state)
CREATE TABLE IF NOT EXISTS lead_snapshots (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    enriched_data TEXT NOT NULL, -- JSON string of enriched data
    score REAL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (lead_id) REFERENCES leads (id)
);

-- Outreach events table
CREATE TABLE IF NOT EXISTS outreach_events (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    event_type TEXT NOT NULL, -- sent, delivered, opened, clicked, replied, bounced
    payload TEXT, -- JSON string of event data
    external_id TEXT, -- Smartlead event ID
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (lead_id) REFERENCES leads (id)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_leads_project_id ON leads (project_id);
CREATE INDEX IF NOT EXISTS idx_leads_email ON leads (email);
CREATE INDEX IF NOT EXISTS idx_leads_qualified ON leads (qualified);
CREATE INDEX IF NOT EXISTS idx_leads_outreach_status ON leads (outreach_status);
CREATE INDEX IF NOT EXISTS idx_enrichment_jobs_project_id ON enrichment_jobs (project_id);
CREATE INDEX IF NOT EXISTS idx_enrichment_jobs_status ON enrichment_jobs (status);
CREATE INDEX IF NOT EXISTS idx_lead_snapshots_lead_id ON lead_snapshots (lead_id);
CREATE INDEX IF NOT EXISTS idx_outreach_events_lead_id ON outreach_events (lead_id);
CREATE INDEX IF NOT EXISTS idx_outreach_events_type ON outreach_events (event_type);

-- Triggers for updating timestamps
CREATE TRIGGER IF NOT EXISTS update_projects_timestamp
    AFTER UPDATE ON projects
BEGIN
    UPDATE projects SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_leads_timestamp
    AFTER UPDATE ON leads
BEGIN
    UPDATE leads SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;