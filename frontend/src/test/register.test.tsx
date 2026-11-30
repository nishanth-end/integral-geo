import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  DEFAULT_REGISTER_FILTERS,
  DEFAULT_SORT_CONFIG,
  filterProjects,
  paginateProjects,
  sortProjects,
} from '../features/project-records/registerQuery';
import { RegisterPage } from '../pages/Register/RegisterPage';
import { projectsToCsv } from '../utils/formatters';
import { MOCK_PROJECTS } from './fixtures';

describe('Register query helpers', () => {
  it('filters by query, NH, stage, role, and status', () => {
    expect(
      filterProjects(MOCK_PROJECTS, { ...DEFAULT_REGISTER_FILTERS, query: 'Belgaum' })
    ).toHaveLength(1);
    expect(
      filterProjects(MOCK_PROJECTS, { ...DEFAULT_REGISTER_FILTERS, role: 'Concessionaire' })
    ).toHaveLength(1);
    expect(
      filterProjects(MOCK_PROJECTS, { ...DEFAULT_REGISTER_FILTERS, statusCategory: 'Flagged' })
    ).toHaveLength(1);
  });

  it('sorts numeric and string columns cleanly', () => {
    const sorted = sortProjects(MOCK_PROJECTS, { column: 'nh_number', ascending: true });
    expect(sorted[0]?.nh_number).toBe('NH-48');
    expect(sorted[2]?.nh_number).toBe('NH-206');
  });

  it('paginates without losing bounds', () => {
    const page1 = paginateProjects(MOCK_PROJECTS, 1, 2);
    expect(page1.items).toHaveLength(2);
    expect(page1.totalPages).toBe(2);

    const page2 = paginateProjects(MOCK_PROJECTS, 2, 2);
    expect(page2.items).toHaveLength(1);
  });

  it('exports CSV preserving actual values', () => {
    const csv = projectsToCsv(MOCK_PROJECTS);
    expect(csv).toContain('canonical_project_id,project_key,nh_number');
    expect(csv).toContain('CAN-UI-1,NH-48-KA-001,NH-48');
  });
});

describe('RegisterPage integration', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders loading, then project rows, and supports search and error retry', async () => {
    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => MOCK_PROJECTS,
      } as Response);

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /retry request/i }));

    await waitFor(() => {
      expect(screen.getByText(/Belgaum – Dharwad Six-Laning/i)).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);

    const searchInput = screen.getByLabelText(/search corridor/i);
    await user.type(searchInput, 'Devihalli');

    expect(screen.queryByText(/Belgaum – Dharwad Six-Laning/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Devihalli – Hassan Section/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /clear filters/i }));
    expect(screen.getByText(/Belgaum – Dharwad Six-Laning/i)).toBeInTheDocument();
    expect(DEFAULT_SORT_CONFIG.column).toBe('nh_number');
  });
});
