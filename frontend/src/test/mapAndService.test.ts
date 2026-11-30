import { describe, expect, it, vi, beforeEach } from 'vitest';
import {
  DEFAULT_MAP_FILTERS,
  filterGeoJSONFeatures,
  filterUnplacedProjects,
  isPre2010Flagged,
} from '../features/map/mapFilters';
import { computeDatasetStats, getProjectById } from '../services/projectService';
import { MOCK_GEOJSON_FEATURES, MOCK_PROJECTS, MOCK_UNPLACED } from './fixtures';

describe('Map filters', () => {
  it('filters GeoJSON features by query, NH, and geocode scope', () => {
    expect(filterGeoJSONFeatures(MOCK_GEOJSON_FEATURES, DEFAULT_MAP_FILTERS)).toHaveLength(1);
    expect(
      filterGeoJSONFeatures(MOCK_GEOJSON_FEATURES, {
        ...DEFAULT_MAP_FILTERS,
        nhNumber: 'NH-75',
      })
    ).toHaveLength(0);
    expect(
      filterGeoJSONFeatures(MOCK_GEOJSON_FEATURES, {
        ...DEFAULT_MAP_FILTERS,
        geocodeScope: 'Unplaced',
      })
    ).toHaveLength(0);
  });

  it('distinguishes pre-2010 flagged records from other unplaced records', () => {
    expect(isPre2010Flagged(MOCK_UNPLACED[0]!)).toBe(true);
    expect(isPre2010Flagged(MOCK_UNPLACED[1]!)).toBe(false);

    const flaggedOnly = filterUnplacedProjects(MOCK_UNPLACED, {
      ...DEFAULT_MAP_FILTERS,
      geocodeScope: 'Flagged',
    });
    expect(flaggedOnly).toHaveLength(1);
    expect(flaggedOnly[0]?.canonical_project_id).toBe('CAN-BFA-2');
  });
});

describe('Project service & dataset stats', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('computes accurate counts from project records without hardcoding', () => {
    const stats = computeDatasetStats(MOCK_PROJECTS);
    expect(stats.total).toBe(3);
    expect(stats.mapped).toBe(1);
    expect(stats.unplaced).toBe(2);
    expect(stats.flaggedPre2010).toBe(1);
    expect(stats.unplacedOther).toBe(1);
    expect(stats.distinctHighways).toBe(3);
  });

  it('looks up project by canonical_project_id or project_key', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => MOCK_PROJECTS,
    } as Response);

    const byCanonical = await getProjectById('CAN-UI-1');
    expect(byCanonical?.nh_number).toBe('NH-48');

    const byKey = await getProjectById('NH-206-KA-002');
    expect(byKey?.canonical_project_id).toBe('CAN-BFA-2');

    const missing = await getProjectById('DOES-NOT-EXIST');
    expect(missing).toBeNull();
  });
});
