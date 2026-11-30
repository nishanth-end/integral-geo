import type { ProjectRecord } from '../types/project';

export function formatChainage(
  startKm: number | null | undefined,
  endKm: number | null | undefined
): string {
  if (startKm !== null && startKm !== undefined && endKm !== null && endKm !== undefined) {
    return `Km ${startKm.toFixed(1)} – ${endKm.toFixed(1)}`;
  }
  if (startKm !== null && startKm !== undefined) {
    return `Km ${startKm.toFixed(1)}`;
  }
  return 'Not available in dataset';
}

export function formatChainageShort(
  startKm: number | null | undefined,
  endKm: number | null | undefined
): string {
  if (startKm !== null && startKm !== undefined && endKm !== null && endKm !== undefined) {
    return `${startKm.toFixed(1)} – ${endKm.toFixed(1)}`;
  }
  if (startKm !== null && startKm !== undefined) {
    return `Km ${startKm.toFixed(1)}`;
  }
  return '—';
}

export function formatLanes(
  lanesMin: number | null | undefined,
  lanesMax: number | null | undefined
): string {
  if (lanesMin !== null && lanesMin !== undefined && lanesMax !== null && lanesMax !== undefined) {
    return lanesMin === lanesMax ? `${lanesMin}-lane` : `${lanesMin}–${lanesMax}-lane`;
  }
  if (lanesMin !== null && lanesMin !== undefined) {
    return `${lanesMin}-lane`;
  }
  return 'Not specified in source';
}

export function formatCostCr(costCr: number | null | undefined): string {
  if (costCr === null || costCr === undefined) {
    return 'Not available in current dataset';
  }
  return `₹${costCr.toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} Cr`;
}

export function escapeCsvCell(value: unknown): string {
  if (value === null || value === undefined) {
    return '';
  }
  const str = String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function projectsToCsv(projects: ProjectRecord[]): string {
  const headers = [
    'canonical_project_id',
    'project_key',
    'nh_number',
    'corridor_name',
    'chainage_start_km',
    'chainage_end_km',
    'total_length_km',
    'source_document_label',
    'status',
    'entity_role',
    'contractors_display',
    'cost_cr',
    'mode',
    'status_category',
    'geocode_status',
    'geocode_method',
    'geocode_confidence',
    'source_document',
    'state_raw',
  ] as const;

  const lines = [headers.join(',')];
  for (const project of projects) {
    const row = headers.map((key) => escapeCsvCell(project[key]));
    lines.push(row.join(','));
  }
  return lines.join('\r\n');
}

export function downloadCsv(csvContent: string, filename: string): void {
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
