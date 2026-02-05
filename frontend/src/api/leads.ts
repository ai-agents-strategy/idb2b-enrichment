import { apiClient } from './client';
import type { Lead, LeadImportResponse } from '@/types/lead';

export const leadsAPI = {
  async list(projectId: string, limit = 100, offset = 0): Promise<Lead[]> {
    return apiClient.get(`/api/v1/leads/?project_id=${projectId}&limit=${limit}&offset=${offset}`);
  },

  async get(leadId: string): Promise<Lead> {
    return apiClient.get(`/api/v1/leads/${leadId}`);
  },

  async import(projectId: string, file: File): Promise<LeadImportResponse> {
    const formData = new FormData();
    formData.append('project_id', projectId);
    formData.append('file', file);

    return apiClient.upload('/api/v1/leads/import', formData);
  },
};