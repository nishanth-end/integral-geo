export type GeocodeStatusCategory = 'Mapped' | 'Unplaced';

export interface ProjectRecord {
  id: number;
  canonical_project_id: string;
  project_key: string;
  nh_number: string;
  nh_numbers: string[];
  corridor_name: string;
  chainage_start_km: number | null;
  chainage_end_km: number | null;
  total_length_km: number | null;
  package_label: string | null;
  lanes_min: number | null;
  lanes_max: number | null;
  has_paved_shoulder: boolean | null;
  contractor_raw: string | null;
  contractors: string[];
  contractors_display: string;
  entity_role: string;
  cost_cr: number | null;
  mode: string | null;
  status: string;
  source_document: string;
  source_document_label: string;
  state_raw: string;
  lat_start: number | null;
  lng_start: number | null;
  lat_end: number | null;
  lng_end: number | null;
  geocode_method: string | null;
  geocode_confidence: string | null;
  geocode_status: string;
  status_category: GeocodeStatusCategory;
}

export interface UnplacedProject {
  id: number;
  canonical_project_id: string;
  project_key: string;
  nh_number: string | null;
  corridor_name: string;
  chainage_start_km: number | null;
  chainage_end_km: number | null;
  contractor_raw: string | null;
  entity_role: string | null;
  status: string;
  source_document: string;
  state_raw: string;
  reason: string;
}

export interface ProjectFeatureProperties {
  id: number;
  canonical_project_id: string;
  project_key: string;
  nh_number: string | null;
  nh_numbers: string[];
  corridor_name: string;
  chainage_start_km: number | null;
  chainage_end_km: number | null;
  total_length_km: number | null;
  package_label: string | null;
  lanes_min: number | null;
  lanes_max: number | null;
  has_paved_shoulder: boolean | null;
  contractor_raw: string | null;
  contractors: string[];
  entity_role: string | null;
  cost_cr: number | null;
  mode: string | null;
  status: string;
  source_document: string;
  state_raw: string;
  geocode_method: string | null;
  geocode_confidence: string | null;
}

export type GeoJSONGeometry =
  | {
      type: 'Point';
      coordinates: [number, number];
    }
  | {
      type: 'LineString';
      coordinates: [number, number][];
    };

export interface ProjectGeoJSONFeature {
  type: 'Feature';
  geometry: GeoJSONGeometry;
  properties: ProjectFeatureProperties;
}

export interface ProjectGeoJSONCollection {
  type: 'FeatureCollection';
  features: ProjectGeoJSONFeature[];
}

export interface DatasetStats {
  total: number;
  mapped: number;
  unplaced: number;
  flaggedPre2010: number;
  unplacedOther: number;
  stageCounts: Record<string, number>;
  distinctHighways: number;
}

export interface RegisterFilters {
  query: string;
  nhNumber: string;
  stage: string;
  role: string;
  statusCategory: string;
}

export type SortColumn =
  | 'nh_number'
  | 'chainage_start_km'
  | 'corridor_name'
  | 'source_document_label'
  | 'contractors_display'
  | 'geocode_status'
  | 'canonical_project_id';

export interface SortConfig {
  column: SortColumn;
  ascending: boolean;
}
