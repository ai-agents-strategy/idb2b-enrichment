import { apiClient } from './client';
import type { EnrichmentJob, EnrichmentJobCreate } from '@/types/lead';

export const enrichmentAPI = {
  async run(job: EnrichmentJobCreate): Promise<EnrichmentJob> {
    return apiClient.post('/api/v1/enrichment/run', job);
  },

  async get(jobId: string): Promise<EnrichmentJob> {
    return apiClient.get(`/api/v1/enrichment/${jobId}`);
  },
};