import type { ProjectGeoJSONFeature, UnplacedProject } from '../../types/project';

export interface MapFilterState {
  query: string;
  nhNumber: string;
  stage: string;
  geocodeScope: 'ALL' | 'Mapped' | 'Unplaced' | 'Flagged';
}

export const DEFAULT_MAP_FILTERS: MapFilterState = {
  query: '',
  nhNumber: 'ALL',
  stage: 'ALL',
  geocodeScope: 'ALL',
};

export function filterGeoJSONFeatures(
  features: ProjectGeoJSONFeature[],
  filters: MapFilterState
): ProjectGeoJSONFeature[] {
  if (filters.geocodeScope === 'Unplaced' || filters.geocodeScope === 'Flagged') {
    return [];
  }

  const q = filters.query.trim().toLowerCase();

  return features.filter((feat) => {
    const p = feat.properties;
    if (filters.nhNumber !== 'ALL' && p.nh_number !== filters.nhNumber) {
      return false;
    }
    if (filters.stage !== 'ALL' && p.status !== filters.stage) {
      return false;
    }
    if (q) {
      const hay = [
        p.corridor_name,
        p.nh_number,
        p.contractor_raw,
        p.project_key,
        p.canonical_project_id,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

export function isPre2010Flagged(item: UnplacedProject): boolean {
  return Boolean(item.reason && item.reason.toLowerCase().includes('pre-2010'));
}

export function filterUnplacedProjects(
  items: UnplacedProject[],
  filters: MapFilterState
): UnplacedProject[] {
  if (filters.geocodeScope === 'Mapped') {
    return [];
  }

  const q = filters.query.trim().toLowerCase();

  return items.filter((item) => {
    const flagged = isPre2010Flagged(item);
    if (filters.geocodeScope === 'Flagged' && !flagged) {
      return false;
    }
    if (filters.geocodeScope === 'Unplaced' && flagged) {
      return false;
    }
    if (filters.nhNumber !== 'ALL' && item.nh_number !== filters.nhNumber) {
      return false;
    }
    if (filters.stage !== 'ALL' && item.status !== filters.stage) {
      return false;
    }
    if (q) {
      const hay = [
        item.corridor_name,
        item.nh_number,
        item.contractor_raw,
        item.project_key,
        item.canonical_project_id,
        item.reason,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}
