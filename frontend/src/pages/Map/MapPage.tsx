import { useCallback, useMemo, useState } from 'react';
import { ErrorState, LoadingState } from '../../components/feedback/FeedbackStates';
import { Button } from '../../components/ui/Button';
import { EditorialLabel } from '../../components/ui/EditorialLabel';
import { StatusLabel } from '../../components/ui/StatusLabel';
import { LeafletMapCanvas } from '../../features/map/LeafletMapCanvas';
import {
  DEFAULT_MAP_FILTERS,
  filterGeoJSONFeatures,
  filterUnplacedProjects,
  isPre2010Flagged,
  type MapFilterState,
} from '../../features/map/mapFilters';
import { MapLegend } from '../../features/map/MapLegend';
import {
  SelectedProjectPanel,
  type SelectedMapRecord,
} from '../../features/map/SelectedProjectPanel';
import { useAsyncData } from '../../hooks/useAsyncData';
import { getProjectsGeoJSON, getUnplacedProjects } from '../../services/projectService';
import styles from './MapPage.module.css';

export function MapPage() {
  const fetchMapData = useCallback(async (signal: AbortSignal) => {
    const [geojson, unplaced] = await Promise.all([
      getProjectsGeoJSON(signal),
      getUnplacedProjects(signal),
    ]);
    return { geojson, unplaced };
  }, []);

  const { data, loading, error, reload } = useAsyncData(fetchMapData);
  const [filters, setFilters] = useState<MapFilterState>(DEFAULT_MAP_FILTERS);
  const [filtersOpenMobile, setFiltersOpenMobile] = useState(false);
  const [selected, setSelected] = useState<SelectedMapRecord | null>(null);

  const nhOptions = useMemo(() => {
    if (!data) return [];
    const set = new Set<string>();
    for (const f of data.geojson.features) {
      if (f.properties.nh_number) set.add(f.properties.nh_number);
    }
    for (const u of data.unplaced) {
      if (u.nh_number) set.add(u.nh_number);
    }
    return Array.from(set).sort((a, b) => {
      const nA = parseInt(a.replace(/\D/g, ''), 10) || 0;
      const nB = parseInt(b.replace(/\D/g, ''), 10) || 0;
      return nA - nB || a.localeCompare(b);
    });
  }, [data]);

  const stageOptions = useMemo(() => {
    if (!data) return [];
    const set = new Set<string>();
    for (const f of data.geojson.features) {
      if (f.properties.status) set.add(f.properties.status);
    }
    for (const u of data.unplaced) {
      if (u.status) set.add(u.status);
    }
    return Array.from(set).sort();
  }, [data]);

  const visibleFeatures = useMemo(
    () => (data ? filterGeoJSONFeatures(data.geojson.features, filters) : []),
    [data, filters]
  );

  const visibleUnplaced = useMemo(
    () => (data ? filterUnplacedProjects(data.unplaced, filters) : []),
    [data, filters]
  );

  const selectedKey = selected ? selected.data.project_key : null;

  const hasActiveFilters =
    filters.query !== '' ||
    filters.nhNumber !== 'ALL' ||
    filters.stage !== 'ALL' ||
    filters.geocodeScope !== 'ALL';

  return (
    <div className={styles.page}>
      <div className={styles.topBar}>
        <div className={styles.titleBlock}>
          <EditorialLabel>Spatial Survey · Karnataka NH Network</EditorialLabel>
          <h1>Interactive Survey Map</h1>
          <p className={styles.subtitle}>
            Approximate highway alignments and point structures from the August 2026 NHAI MIS
            snapshot.
          </p>
        </div>

        <Button
          className={styles.filterToggle}
          aria-expanded={filtersOpenMobile}
          aria-controls="map-filters-panel"
          onClick={() => setFiltersOpenMobile((prev) => !prev)}
        >
          {filtersOpenMobile ? 'Hide Filters' : 'Show Filters'}
        </Button>
      </div>

      <section
        id="map-filters-panel"
        aria-label="Map filters"
        className={`${styles.filtersPanel} ${!filtersOpenMobile ? styles.filtersCollapsed : ''}`.trim()}
      >
        <div className={styles.field}>
          <label htmlFor="map-search" className={styles.fieldLabel}>
            Search corridor, NH, contractor, or ID
          </label>
          <input
            id="map-search"
            type="search"
            className={styles.input}
            placeholder="e.g. NH-48, Hubli, Ashoka Buildcon..."
            value={filters.query}
            onChange={(e) => setFilters((prev) => ({ ...prev, query: e.target.value }))}
          />
        </div>

        <div className={styles.field}>
          <label htmlFor="map-nh-filter" className={styles.fieldLabel}>
            Highway (NH)
          </label>
          <select
            id="map-nh-filter"
            className={styles.select}
            value={filters.nhNumber}
            onChange={(e) => setFilters((prev) => ({ ...prev, nhNumber: e.target.value }))}
          >
            <option value="ALL">All Highways</option>
            {nhOptions.map((nh) => (
              <option key={nh} value={nh}>
                {nh}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.field}>
          <label htmlFor="map-stage-filter" className={styles.fieldLabel}>
            MIS Report Stage
          </label>
          <select
            id="map-stage-filter"
            className={styles.select}
            value={filters.stage}
            onChange={(e) => setFilters((prev) => ({ ...prev, stage: e.target.value }))}
          >
            <option value="ALL">All Stages</option>
            {stageOptions.map((stage) => (
              <option key={stage} value={stage}>
                {stage}
              </option>
            ))}
          </select>
        </div>

        <div className={styles.field}>
          <label htmlFor="map-status-filter" className={styles.fieldLabel}>
            Geocoding Scope
          </label>
          <select
            id="map-status-filter"
            className={styles.select}
            value={filters.geocodeScope}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                geocodeScope: e.target.value as MapFilterState['geocodeScope'],
              }))
            }
          >
            <option value="ALL">All Records</option>
            <option value="Mapped">Mapped Only</option>
            <option value="Unplaced">Unplaced Only</option>
            <option value="Flagged">Flagged (Pre-2010 NH)</option>
          </select>
        </div>

        <div>
          <Button
            variant="subtle"
            disabled={!hasActiveFilters}
            onClick={() => setFilters(DEFAULT_MAP_FILTERS)}
          >
            Clear filters
          </Button>
        </div>
      </section>

      {loading && <LoadingState label="Loading GeoJSON alignments and unplaced register..." />}
      {error && <ErrorState message={error} onRetry={reload} />}

      {data && (
        <div className={styles.workspace}>
          <div className={styles.mapColumn}>
            <div className={styles.mapViewport}>
              <LeafletMapCanvas
                features={visibleFeatures}
                selectedKey={selectedKey}
                onSelectFeature={(props) => setSelected({ kind: 'mapped', data: props })}
              />
            </div>
            <MapLegend />
          </div>

          <aside className={styles.sideColumn} aria-label="Selected project and unplaced register">
            {selected && (
              <SelectedProjectPanel selected={selected} onClose={() => setSelected(null)} />
            )}

            <section className={styles.registerBox} aria-label="Unplaced and flagged projects">
              <div className={styles.registerHeader}>
                <span className={styles.registerTitle}>Unplaced / Flagged Register</span>
                <span className="mono-data" style={{ fontSize: '0.75rem' }}>
                  {visibleUnplaced.length} of {data.unplaced.length}
                </span>
              </div>

              {visibleUnplaced.length === 0 ? (
                <p className={styles.emptyNote}>
                  No unplaced or flagged records match the active filters.
                </p>
              ) : (
                <ul className={styles.registerList}>
                  {visibleUnplaced.map((item) => {
                    const flagged = isPre2010Flagged(item);
                    const isSelected = selectedKey === item.project_key;
                    return (
                      <li key={item.project_key} className={styles.registerItem}>
                        <button
                          type="button"
                          className={`${styles.registerButton} ${isSelected ? styles.registerButtonSelected : ''}`.trim()}
                          onClick={() => setSelected({ kind: 'unplaced', data: item })}
                        >
                          <div className={styles.itemHead}>
                            <span className={styles.itemNh}>{item.nh_number || 'NO-NH'}</span>
                            <span>{item.canonical_project_id}</span>
                          </div>
                          <div className={styles.itemTitle}>
                            {item.corridor_name || 'Untitled Highway Section'}
                          </div>
                          <div>
                            <StatusLabel
                              tone={flagged ? 'flagged' : 'unplaced'}
                              label={item.reason}
                            />
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
          </aside>
        </div>
      )}
    </div>
  );
}
