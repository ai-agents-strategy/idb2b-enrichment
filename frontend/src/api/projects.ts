import { apiClient } from './client';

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

export const projectsAPI = {
  async list(): Promise<Project[]> {
    return apiClient.get('/api/v1/projects/');
  },

  async get(projectId: string): Promise<Project> {
    return apiClient.get(`/api/v1/projects/${projectId}`);
  },

  async create(project: ProjectCreate): Promise<Project> {
    return apiClient.post('/api/v1/projects/', project);
  },
};