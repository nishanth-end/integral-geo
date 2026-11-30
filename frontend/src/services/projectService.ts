import type {
  DatasetStats,
  ProjectGeoJSONCollection,
  ProjectRecord,
  UnplacedProject,
} from '../types/project';
import { fetchJson } from './api';

export async function getAllProjects(signal?: AbortSignal): Promise<ProjectRecord[]> {
  return fetchJson<ProjectRecord[]>('all_projects.json', signal);
}

export async function getProjectsGeoJSON(signal?: AbortSignal): Promise<ProjectGeoJSONCollection> {
  return fetchJson<ProjectGeoJSONCollection>('projects.geojson', signal);
}

export async function getUnplacedProjects(signal?: AbortSignal): Promise<UnplacedProject[]> {
  return fetchJson<UnplacedProject[]>('unplaced_projects.json', signal);
}

export async function getProjectById(
  id: string,
  signal?: AbortSignal
): Promise<ProjectRecord | null> {
  const projects = await getAllProjects(signal);
  const decoded = decodeURIComponent(id).trim();
  return (
    projects.find(
      (p) => p.canonical_project_id === decoded || p.project_key === decoded
    ) ?? null
  );
}

export function computeDatasetStats(projects: ProjectRecord[]): DatasetStats {
  const total = projects.length;
  const mapped = projects.filter((p) => p.status_category === 'Mapped').length;
  const flaggedPre2010 = projects.filter(
    (p) => p.geocode_status && p.geocode_status.includes('Pre-2010')
  ).length;
  const unplaced = total - mapped;
  const unplacedOther = Math.max(0, unplaced - flaggedPre2010);

  const stageCounts: Record<string, number> = {};
  const nhSet = new Set<string>();

  for (const p of projects) {
    const stage = p.source_document_label || p.status || 'Unspecified';
    stageCounts[stage] = (stageCounts[stage] || 0) + 1;
    if (p.nh_number && p.nh_number !== 'NO-NH') {
      nhSet.add(p.nh_number);
    }
  }

  return {
    total,
    mapped,
    unplaced,
    flaggedPre2010,
    unplacedOther,
    stageCounts,
    distinctHighways: nhSet.size,
  };
}
