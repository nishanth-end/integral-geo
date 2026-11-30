import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState, ErrorState, LoadingState } from '../../components/feedback/FeedbackStates';
import { Button } from '../../components/ui/Button';
import { PageHeader } from '../../components/ui/PageHeader';
import { StatusLabel } from '../../components/ui/StatusLabel';
import { getGeocodeTone } from '../../utils/geocodeTone';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import {
  DEFAULT_REGISTER_FILTERS,
  DEFAULT_SORT_CONFIG,
  filterProjects,
  paginateProjects,
  sortProjects,
} from '../../features/project-records/registerQuery';
import { useAsyncData } from '../../hooks/useAsyncData';
import { getAllProjects } from '../../services/projectService';
import type { RegisterFilters, SortColumn, SortConfig } from '../../types/project';
import { downloadCsv, formatChainageShort, projectsToCsv } from '../../utils/formatters';
import styles from './RegisterPage.module.css';

const PAGE_SIZE = 25;

const COLUMNS: Array<{ key: SortColumn; label: string }> = [
  { key: 'nh_number', label: 'NH Ref' },
  { key: 'chainage_start_km', label: 'Chainage (Km)' },
  { key: 'corridor_name', label: 'Corridor / Project Description' },
  { key: 'source_document_label', label: 'MIS Stage' },
  { key: 'contractors_display', label: 'Executing Entity' },
  { key: 'geocode_status', label: 'Geocode Status' },
  { key: 'canonical_project_id', label: 'Canonical ID' },
];

export function RegisterPage() {
  const { data: projects, loading, error, reload } = useAsyncData(getAllProjects);
  const [filters, setFilters] = useState<RegisterFilters>(DEFAULT_REGISTER_FILTERS);
  const [sort, setSort] = useState<SortConfig>(DEFAULT_SORT_CONFIG);
  const [page, setPage] = useState<number>(1);

  const nhOptions = useMemo(() => {
    if (!projects) return [];
    const set = new Set<string>();
    for (const p of projects) {
      if (p.nh_number && p.nh_number !== 'NO-NH') set.add(p.nh_number);
    }
    return Array.from(set).sort((a, b) => {
      const nA = parseInt(a.replace(/\D/g, ''), 10) || 0;
      const nB = parseInt(b.replace(/\D/g, ''), 10) || 0;
      return nA - nB || a.localeCompare(b);
    });
  }, [projects]);

  const stageOptions = useMemo(() => {
    if (!projects) return [];
    const set = new Set<string>();
    for (const p of projects) {
      if (p.source_document_label) set.add(p.source_document_label);
    }
    return Array.from(set).sort();
  }, [projects]);

  const filteredAndSorted = useMemo(() => {
    if (!projects) return [];
    const filtered = filterProjects(projects, filters);
    return sortProjects(filtered, sort);
  }, [projects, filters, sort]);

  const { items: pageItems, totalPages, currentPage } = useMemo(
    () => paginateProjects(filteredAndSorted, page, PAGE_SIZE),
    [filteredAndSorted, page]
  );

  const updateFilter = <K extends keyof RegisterFilters>(key: K, value: RegisterFilters[K]) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const handleSort = (column: SortColumn) => {
    setSort((prev) =>
      prev.column === column
        ? { column, ascending: !prev.ascending }
        : { column, ascending: true }
    );
  };

  const handleReset = () => {
    setFilters(DEFAULT_REGISTER_FILTERS);
    setSort(DEFAULT_SORT_CONFIG);
    setPage(1);
  };

  const handleExportCsv = () => {
    const csv = projectsToCsv(filteredAndSorted);
    downloadCsv(csv, 'integral-geo-karnataka-register.csv');
  };

  const hasActiveFilters =
    filters.query !== '' ||
    filters.nhNumber !== 'ALL' ||
    filters.stage !== 'ALL' ||
    filters.role !== 'ALL' ||
    filters.statusCategory !== 'ALL';

  return (
    <div className={styles.page}>
      <PageHeader
        kicker="Public-Records Register · Karnataka NHAI"
        title="Searchable Project Register"
        lead="All NHAI road development, maintenance, and study records extracted from the August 2026 Karnataka MIS reports. Select any corridor to inspect its full record."
        meta={
          <>
            <span>Snapshot: {EDITORIAL_CONTENT.site.snapshotLabel}</span>
            <span>Source: 4 NHAI MIS PDFs</span>
            {projects && <span>Total records: {projects.length}</span>}
          </>
        }
      />

      <section className={styles.controls} aria-label="Search and filter register">
        <div className={styles.field}>
          <label htmlFor="register-search" className={styles.label}>
            Search corridor, NH, contractor, or ID
          </label>
          <input
            id="register-search"
            type="search"
            className={styles.input}
            placeholder="Search NH-48, Hubli, contractor, CAN-..."
            value={filters.query}
            onChange={(e) => updateFilter('query', e.target.value)}
          />
        </div>

        <div className={styles.field}>
          <label htmlFor="register-nh" className={styles.label}>
            Highway (NH)
          </label>
          <select
            id="register-nh"
            className={styles.select}
            value={filters.nhNumber}
            onChange={(e) => updateFilter('nhNumber', e.target.value)}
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
          <label htmlFor="register-stage" className={styles.label}>
            MIS Report Stage
          </label>
          <select
            id="register-stage"
            className={styles.select}
            value={filters.stage}
            onChange={(e) => updateFilter('stage', e.target.value)}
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
          <label htmlFor="register-role" className={styles.label}>
            Entity Role
          </label>
          <select
            id="register-role"
            className={styles.select}
            value={filters.role}
            onChange={(e) => updateFilter('role', e.target.value)}
          >
            <option value="ALL">All Roles</option>
            <option value="Contractor">Contractor</option>
            <option value="Concessionaire">Concessionaire</option>
            <option value="DPR Consultant">DPR Consultant</option>
          </select>
        </div>

        <div className={styles.field}>
          <label htmlFor="register-status" className={styles.label}>
            Geocode Status
          </label>
          <select
            id="register-status"
            className={styles.select}
            value={filters.statusCategory}
            onChange={(e) => updateFilter('statusCategory', e.target.value)}
          >
            <option value="ALL">All Statuses</option>
            <option value="Mapped">Mapped on Grid</option>
            <option value="Unplaced">Unplaced</option>
            <option value="Flagged">Flagged (Pre-2010 NH)</option>
          </select>
        </div>

        <div>
          <Button variant="subtle" onClick={handleReset} disabled={!hasActiveFilters}>
            Clear filters
          </Button>
        </div>
      </section>

      {loading && <LoadingState label="Loading project register from all_projects.json..." />}
      {error && <ErrorState message={error} onRetry={reload} />}

      {projects && (
        <>
          <div className={styles.statusBar}>
            <div>
              Showing <strong className="mono-data">{filteredAndSorted.length}</strong> of{' '}
              <strong className="mono-data">{projects.length}</strong> records
            </div>
            <div className={styles.statusActions}>
              <span className="mono-data" style={{ fontSize: '0.75rem' }}>
                Page {currentPage} of {totalPages}
              </span>
              <Button
                variant="default"
                onClick={handleExportCsv}
                disabled={filteredAndSorted.length === 0}
              >
                Export Filtered CSV ({filteredAndSorted.length})
              </Button>
            </div>
          </div>

          {pageItems.length === 0 ? (
            <EmptyState
              title="No matching project records"
              message="No records in the August 2026 snapshot match your active search or filter criteria."
              action={
                <Button variant="default" onClick={handleReset}>
                  Reset all filters
                </Button>
              }
            />
          ) : (
            <>
              <div className={styles.tableWrap}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      {COLUMNS.map((col) => {
                        const isSorted = sort.column === col.key;
                        const ariaSort = isSorted
                          ? sort.ascending
                            ? 'ascending'
                            : 'descending'
                          : 'none';
                        return (
                          <th key={col.key} scope="col" aria-sort={ariaSort}>
                            <button
                              type="button"
                              className={styles.sortButton}
                              onClick={() => handleSort(col.key)}
                            >
                              <span>{col.label}</span>
                              <span aria-hidden="true">
                                {isSorted ? (sort.ascending ? '↑' : '↓') : '↕'}
                              </span>
                            </button>
                          </th>
                        );
                      })}
                    </tr>
                  </thead>
                  <tbody>
                    {pageItems.map((project) => (
                      <tr key={project.canonical_project_id}>
                        <td className={styles.nhCell}>{project.nh_number || 'NO-NH'}</td>
                        <td className={styles.chainageCell}>
                          {formatChainageShort(project.chainage_start_km, project.chainage_end_km)}
                        </td>
                        <td>
                          <Link
                            to={`/projects/${encodeURIComponent(project.canonical_project_id)}`}
                            className={styles.corridorLink}
                          >
                            {project.corridor_name || 'Untitled Section'}
                          </Link>
                        </td>
                        <td>{project.source_document_label || project.status}</td>
                        <td>
                          {project.entity_role && project.entity_role !== 'Not listed' && (
                            <span className={styles.roleTag}>{project.entity_role}</span>
                          )}
                          <span>{project.contractors_display || 'Not listed'}</span>
                        </td>
                        <td>
                          <StatusLabel
                            tone={getGeocodeTone(project.geocode_status)}
                            label={project.geocode_status}
                          />
                        </td>
                        <td className={styles.idCell}>
                          <Link
                            to={`/projects/${encodeURIComponent(project.canonical_project_id)}`}
                          >
                            {project.canonical_project_id}
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <nav className={styles.pagination} aria-label="Register pagination">
                <div className="mono-data" style={{ fontSize: '0.78rem', color: 'var(--color-ink-muted)' }}>
                  Showing {(currentPage - 1) * PAGE_SIZE + 1}–
                  {Math.min(currentPage * PAGE_SIZE, filteredAndSorted.length)} of{' '}
                  {filteredAndSorted.length}
                </div>
                <div className={styles.pageButtons}>
                  <Button
                    variant="default"
                    disabled={currentPage <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    &larr; Previous
                  </Button>
                  <Button
                    variant="default"
                    disabled={currentPage >= totalPages}
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  >
                    Next &rarr;
                  </Button>
                </div>
              </nav>
            </>
          )}
        </>
      )}
    </div>
  );
}
