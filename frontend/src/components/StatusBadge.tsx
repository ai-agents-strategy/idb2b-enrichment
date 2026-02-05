import type { ReactNode } from 'react';

interface StatusBadgeProps {
  status: string;
  children?: ReactNode;
}

const statusStyles: Record<string, string> = {
  // Enrichment statuses
  pending: 'bg-gray-100 text-gray-700 border-gray-300',
  in_progress: 'bg-blue-100 text-blue-700 border-blue-300',
  completed: 'bg-green-100 text-green-700 border-green-300',
  failed: 'bg-red-100 text-red-700 border-red-300',

  // Outreach statuses
  not_sent: 'bg-gray-100 text-gray-700 border-gray-300',
  sent: 'bg-blue-100 text-blue-700 border-blue-300',
  delivered: 'bg-green-100 text-green-700 border-green-300',
  replied: 'bg-purple-100 text-purple-700 border-purple-300',

  // Qualification statuses
  qualified: 'bg-green-100 text-green-700 border-green-300',
  unqualified: 'bg-red-100 text-red-700 border-red-300',
  review: 'bg-yellow-100 text-yellow-700 border-yellow-300',
};

export default function StatusBadge({ status, children }: StatusBadgeProps) {
  const className = statusStyles[status] || statusStyles.pending;

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${className}`}
    >
      {children || status.replace('_', ' ')}
    </span>
  );
}