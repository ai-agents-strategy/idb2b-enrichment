import { createBrowserRouter } from 'react-router-dom';
import Dashboard from '../pages/Dashboard';
import ProjectLeads from '../pages/ProjectLeads';
import DashboardLayout from '../layouts/DashboardLayout';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <DashboardLayout />,
    children: [
      {
        index: true,
        element: <Dashboard />,
      },
      {
        path: 'projects/:projectId/leads',
        element: <ProjectLeads />,
      },
    ],
  },
]);