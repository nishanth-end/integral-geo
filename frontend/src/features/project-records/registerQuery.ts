import type { ProjectRecord, RegisterFilters, SortColumn, SortConfig } from '../../types/project';

export const DEFAULT_REGISTER_FILTERS: RegisterFilters = {
  query: '',
  nhNumber: 'ALL',
  stage: 'ALL',
  role: 'ALL',
  statusCategory: 'ALL',
};

export const DEFAULT_SORT_CONFIG: SortConfig = {
  column: 'nh_number',
  ascending: true,
};

export function filterProjects(
  projects: ProjectRecord[],
  filters: RegisterFilters
): ProjectRecord[] {
  const q = filters.query.trim().toLowerCase();

  return projects.filter((p) => {
    if (q) {
      const hay = [
        p.corridor_name,
        p.nh_number,
        p.contractors_display,
        p.project_key,
        p.canonical_project_id,
        p.state_raw,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      if (!hay.includes(q)) return false;
    }

    if (filters.nhNumber !== 'ALL' && p.nh_number !== filters.nhNumber) {
      return false;
    }

    if (filters.stage !== 'ALL' && p.source_document_label !== filters.stage) {
      return false;
    }

    if (filters.role !== 'ALL') {
      if (!p.entity_role || !p.entity_role.includes(filters.role)) {
        return false;
      }
    }

    if (filters.statusCategory !== 'ALL') {
      if (filters.statusCategory === 'Mapped' && p.status_category !== 'Mapped') {
        return false;
      }
      if (filters.statusCategory === 'Unplaced' && p.status_category !== 'Unplaced') {
        return false;
      }
      if (
        filters.statusCategory === 'Flagged' &&
        !(p.geocode_status && p.geocode_status.includes('Pre-2010'))
      ) {
        return false;
      }
    }

    return true;
  });
}

export function sortProjects(projects: ProjectRecord[], sort: SortConfig): ProjectRecord[] {
  const copy = [...projects];
  const col: SortColumn = sort.column;

  copy.sort((a, b) => {
    const rawA = a[col];
    const rawB = b[col];

    if (rawA === null || rawA === undefined) {
      return rawB === null || rawB === undefined ? 0 : 1;
    }
    if (rawB === null || rawB === undefined) {
      return -1;
    }

    if (typeof rawA === 'number' && typeof rawB === 'number') {
      return sort.ascending ? rawA - rawB : rawB - rawA;
    }

    const cmp = String(rawA)
      .toLowerCase()
      .localeCompare(String(rawB).toLowerCase(), undefined, { numeric: true });
    return sort.ascending ? cmp : -cmp;
  });

  return copy;
}

export function paginateProjects(
  projects: ProjectRecord[],
  page: number,
  pageSize: number
): { items: ProjectRecord[]; totalPages: number; currentPage: number } {
  const totalPages = Math.max(1, Math.ceil(projects.length / pageSize));
  const currentPage = Math.min(Math.max(1, page), totalPages);
  const start = (currentPage - 1) * pageSize;
  return {
    items: projects.slice(start, start + pageSize),
    totalPages,
    currentPage,
  };
}
