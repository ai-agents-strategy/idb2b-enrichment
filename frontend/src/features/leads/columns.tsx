import type { ColumnDef } from '@tanstack/react-table';
import type { Lead } from '@/types/lead';
import StatusBadge from '../../components/StatusBadge';
import { formatDate, formatScore, formatName } from '../../utils/format';

export const leadColumns: ColumnDef<Lead>[] = [
  {
    accessorKey: 'email',
    header: 'Email',
    cell: ({ row }) => (
      <div className="font-mono text-sm">{row.getValue('email')}</div>
    ),
  },
  {
    accessorKey: 'name',
    header: 'Name',
    cell: ({ row }) => {
      const lead = row.original;
      return (
        <div className="font-medium">
          {formatName(lead.first_name, lead.last_name)}
        </div>
      );
    },
  },
  {
    accessorKey: 'company',
    header: 'Company',
    cell: ({ row }) => (
      <div>{row.getValue('company') || '-'}</div>
    ),
  },
  {
    accessorKey: 'title',
    header: 'Title',
    cell: ({ row }) => (
      <div className="text-sm">{row.getValue('title') || '-'}</div>
    ),
  },
  {
    accessorKey: 'score',
    header: 'Score',
    cell: ({ row }) => {
      const score = row.getValue('score') as number | undefined;
      return (
        <div className="font-medium">
          {formatScore(score)}
        </div>
      );
    },
  },
  {
    accessorKey: 'qualified',
    header: 'Qualified',
    cell: ({ row }) => {
      const qualified = row.getValue('qualified') as boolean | undefined;
      if (qualified === undefined) return <span className="text-gray-400">-</span>;
      return (
        <StatusBadge status={qualified ? 'qualified' : 'unqualified'}>
          {qualified ? 'Yes' : 'No'}
        </StatusBadge>
      );
    },
  },
  {
    accessorKey: 'enrichment_status',
    header: 'Enrichment',
    cell: ({ row }) => {
      const status = row.getValue('enrichment_status') as string;
      return <StatusBadge status={status} />;
    },
  },
  {
    accessorKey: 'outreach_status',
    header: 'Outreach',
    cell: ({ row }) => {
      const status = row.getValue('outreach_status') as string;
      return <StatusBadge status={status} />;
    },
  },
  {
    accessorKey: 'created_at',
    header: 'Added',
    cell: ({ row }) => (
      <div className="text-sm text-gray-500">
        {formatDate(row.getValue('created_at'))}
      </div>
    ),
  },
];