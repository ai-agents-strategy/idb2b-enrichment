export interface Lead {
  id: string;
  project_id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  company?: string;
  title?: string;
  score?: number;
  qualified?: boolean;
  enrichment_status?: 'pending' | 'in_progress' | 'completed' | 'failed';
  outreach_status?: 'not_sent' | 'pending' | 'sent' | 'delivered' | 'replied' | 'failed';
  created_at?: string;
  updated_at?: string;
}

export interface Project {
  id: string;
  name: string;
  description?: string;
  created_by: string;
  created_at?: string;
  updated_at?: string;
}

export interface ProjectCreate {
  name: string;
  description?: string;
  created_by: string;
}

export interface LeadImportResponse {
  project_id: string;
  leads_imported: number;
  failed_leads: number;
  errors: Array<Record<string, any>>;
}

export interface EnrichmentJob {
  job_id: string;
  project_id: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  created_at?: string;
  completed_at?: string;
}

export interface EnrichmentJobCreate {
  project_id: string;
}

export interface OutreachSendRequest {
  project_id: string;
  lead_ids: string[];
  campaign_id?: string;
}

export interface OutreachEvent {
  id: string;
  lead_id: string;
  project_id: string;
  event_type: string;
  event_data: Record<string, any>;
  created_at: string;
}

export interface OutreachStats {
  project_id: string;
  total_sent: number;
  total_delivered: number;
  total_replied: number;
  total_failed: number;
  reply_rate: number;
}