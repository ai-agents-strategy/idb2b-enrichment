import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { projectsAPI } from '../api/projects';
import { leadsAPI } from '../api/leads';
import LeadTable from '../features/leads/LeadTable';
import Loader from '../components/Loader';

export default function ProjectLeads() {
  const { projectId } = useParams<{ projectId: string }>();

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsAPI.get(projectId!),
    enabled: !!projectId,
  });

  const { data: leads, isLoading, error } = useQuery({
    queryKey: ['leads', projectId],
    queryFn: () => leadsAPI.list(projectId!),
    enabled: !!projectId,
  });

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader message="Loading leads..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600">Error loading leads: {(error as Error).message}</p>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">
          {project?.name || 'Project Leads'}
        </h1>
        {project?.description && (
          <p className="mt-1 text-sm text-gray-600">{project.description}</p>
        )}
      </div>

      <LeadTable leads={leads || []} projectId={projectId!} />
    </div>
  );
}