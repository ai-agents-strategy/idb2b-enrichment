import { useState } from 'react';
import type { Lead } from '@/types/lead';
import { leadColumns } from './columns';
import DataTable from '../../components/Table/DataTable';
import { useEnrichmentRun, useOutreachSend, useLeadImport } from './hooks';

interface LeadTableProps {
  leads: Lead[];
  projectId: string;
}

export default function LeadTable({ leads, projectId }: LeadTableProps) {
  const [selectedLeads, setSelectedLeads] = useState<Lead[]>([]);

  const enrichmentMutation = useEnrichmentRun(projectId);
  const outreachMutation = useOutreachSend(projectId);
  const importMutation = useLeadImport(projectId);

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      importMutation.mutate(file);
      event.target.value = ''; // Reset input
    }
  };

  const handleEnrichment = () => {
    enrichmentMutation.mutate();
  };

  const handleOutreach = () => {
    if (selectedLeads.length > 0) {
      outreachMutation.mutate({
        leadIds: selectedLeads.map((lead) => lead.id),
      });
    }
  };

  return (
    <div className="space-y-4">
      {/* Action Bar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <label className="relative cursor-pointer bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md text-sm font-medium">
            <span>Import CSV</span>
            <input
              type="file"
              accept=".csv"
              onChange={handleFileUpload}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
          </label>

          <button
            onClick={handleEnrichment}
            disabled={enrichmentMutation.isPending}
            className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-md text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {enrichmentMutation.isPending ? 'Running...' : 'Run Enrichment'}
          </button>

          <button
            onClick={handleOutreach}
            disabled={selectedLeads.length === 0 || outreachMutation.isPending}
            className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-md text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {outreachMutation.isPending
              ? 'Sending...'
              : `Send Outreach (${selectedLeads.length})`}
          </button>
        </div>

        <div className="text-sm text-gray-500">
          {leads.length} lead{leads.length !== 1 ? 's' : ''} total
        </div>
      </div>

      {/* Status Messages */}
      {importMutation.isSuccess && (
        <div className="bg-green-50 border border-green-200 rounded-md p-4">
          <p className="text-green-800 text-sm">
            Successfully imported {importMutation.data.leads_imported} leads
            {importMutation.data.failed_leads > 0 &&
              ` (${importMutation.data.failed_leads} failed)`}
          </p>
        </div>
      )}

      {enrichmentMutation.isSuccess && (
        <div className="bg-green-50 border border-green-200 rounded-md p-4">
          <p className="text-green-800 text-sm">Enrichment process started successfully!</p>
        </div>
      )}

      {outreachMutation.isSuccess && (
        <div className="bg-green-50 border border-green-200 rounded-md p-4">
          <p className="text-green-800 text-sm">
            Outreach sent to {outreachMutation.data.lead_count} leads
          </p>
        </div>
      )}

      {/* Error Messages */}
      {(importMutation.error || enrichmentMutation.error || outreachMutation.error) && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4">
          <p className="text-red-800 text-sm">
            {(importMutation.error as Error)?.message ||
              (enrichmentMutation.error as Error)?.message ||
              (outreachMutation.error as Error)?.message}
          </p>
        </div>
      )}

      {/* Lead Table */}
      {leads.length > 0 ? (
        <DataTable
          data={leads}
          columns={leadColumns}
          onRowSelectionChange={setSelectedLeads}
        />
      ) : (
        <div className="text-center py-12">
          <div className="text-gray-500">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          </div>
          <h3 className="mt-2 text-sm font-medium text-gray-900">No leads</h3>
          <p className="mt-1 text-sm text-gray-500">Get started by importing a CSV file with your leads.</p>
        </div>
      )}
    </div>
  );
}