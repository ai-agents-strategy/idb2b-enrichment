import { useMutation, useQueryClient } from '@tanstack/react-query';
import { leadsAPI } from '../../api/leads';
import { enrichmentAPI } from '../../api/enrichment';
import { outreachAPI } from '../../api/outreach';
import { Lead } from '../../types/lead';

export function useLeadImport(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => leadsAPI.import(projectId, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads', projectId] });
    },
  });
}

export function useEnrichmentRun(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => enrichmentAPI.run({ project_id: projectId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads', projectId] });
    },
  });
}

export function useOutreachSend(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: { leadIds: string[]; campaignId?: string }) =>
      outreachAPI.send({
        project_id: projectId,
        lead_ids: data.leadIds,
        campaign_id: data.campaignId,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads', projectId] });
    },
  });
}