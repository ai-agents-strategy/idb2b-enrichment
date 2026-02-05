import { apiClient } from './client';
import type {
  OutreachSendRequest,
  OutreachEvent,
  OutreachStats,
  Lead,
} from '@/types/lead';

export const outreachAPI = {
  async send(request: OutreachSendRequest): Promise<{ message: string; lead_count: number; campaign_id?: string; project_id: string }> {
    return apiClient.post('/api/v1/outreach/send', request);
  },

  async getEvents(projectId: string): Promise<OutreachEvent[]> {
    return apiClient.get(`/api/v1/outreach/events/${projectId}`);
  },

  async getStats(projectId: string): Promise<OutreachStats> {
    return apiClient.get(`/api/v1/outreach/stats/${projectId}`);
  },

  async getLeadsByStatus(projectId: string, status?: string): Promise<Lead[]> {
    const statusParam = status ? `?status=${status}` : '';
    return apiClient.get(`/api/v1/outreach/leads/${projectId}${statusParam}`);
  },

  async getCampaignPerformance(campaignId: string): Promise<any> {
    return apiClient.get(`/api/v1/outreach/campaign/${campaignId}/performance`);
  },

  async getLeadHistory(leadId: string): Promise<OutreachEvent[]> {
    return apiClient.get(`/api/v1/outreach/lead/${leadId}/history`);
  },

  async checkSmartleadHealth(): Promise<{ status: string; smartlead_connected: boolean; error?: string }> {
    return apiClient.get('/api/v1/outreach/health/smartlead');
  },
};