export function formatDate(dateString: string | undefined): string {
  if (!dateString) return '-';

  return new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(dateString));
}

export function formatScore(score: number | undefined): string {
  if (score === undefined || score === null) return '-';
  return (score * 100).toFixed(1) + '%';
}

export function formatName(firstName?: string, lastName?: string): string {
  if (!firstName && !lastName) return '-';
  return [firstName, lastName].filter(Boolean).join(' ');
}

export function formatEmail(email: string): string {
  return email.toLowerCase();
}

export function formatCompany(company?: string): string {
  return company || '-';
}

export function formatTitle(title?: string): string {
  return title || '-';
}