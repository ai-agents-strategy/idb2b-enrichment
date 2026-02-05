import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { outreachAPI } from '../../api/outreach';
import { enrichmentAPI } from '../../api/enrichment';
import StatusBadge from '../../components/StatusBadge';
import Loader from '../../components/Loader';

interface EnrichmentButtonProps {
  projectId: string;
  onEnrich: () => void;
  isLoading: boolean;
}

export default function EnrichmentButton({
  projectId,
  onEnrich,
  isLoading,
}: EnrichmentButtonProps) {
  const [showStats, setShowStats] = useState(false);

  const { data: outreachStats } = useQuery({
    queryKey: ['outreach-stats', projectId],
    queryFn: () => outreachAPI.getStats(projectId),
    enabled: showStats,
  });

  const { data: smartleadHealth } = useQuery({
    queryKey: ['smartlead-health'],
    queryFn: outreachAPI.checkSmartleadHealth,
    enabled: showStats,
    refetchInterval: 30000, // Check every 30 seconds
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center space-x-4">
        <button
          onClick={onEnrich}
          disabled={isLoading}
          className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-md text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
        >
          {isLoading && <Loader size="sm" />}
          <span>{isLoading ? 'Running Enrichment...' : 'Run Enrichment'}</span>
        </button>

        <button
          onClick={() => setShowStats(!showStats)}
          className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-2 rounded-md text-sm font-medium"
        >
          {showStats ? 'Hide Stats' : 'Show Stats'}
        </button>
      </div>

      {showStats && (
        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-4">
          <h3 className="text-lg font-medium text-gray-900">Project Statistics</h3>

          {outreachStats && (
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">
                  {outreachStats.total_sent}
                </div>
                <div className="text-sm text-gray-500">Sent</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">
                  {outreachStats.total_delivered}
                </div>
                <div className="text-sm text-gray-500">Delivered</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-purple-600">
                  {outreachStats.total_replied}
                </div>
                <div className="text-sm text-gray-500">Replied</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-red-600">
                  {outreachStats.total_failed}
                </div>
                <div className="text-sm text-gray-500">Failed</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">
                  {(outreachStats.reply_rate * 100).toFixed(1)}%
                </div>
                <div className="text-sm text-gray-500">Reply Rate</div>
              </div>
            </div>
          )}

          {smartleadHealth && (
            <div className="border-t pt-4">
              <div className="flex items-center space-x-2">
                <span className="text-sm font-medium text-gray-700">
                  Smartlead Status:
                </span>
                <StatusBadge
                  status={smartleadHealth.smartlead_connected ? 'completed' : 'failed'}
                >
                  {smartleadHealth.smartlead_connected ? 'Connected' : 'Disconnected'}
                </StatusBadge>
              </div>
              {smartleadHealth.error && (
                <p className="text-sm text-red-600 mt-1">{smartleadHealth.error}</p>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}