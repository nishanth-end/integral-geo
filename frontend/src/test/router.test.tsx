import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '../app/router';
import { ProjectDetailPage } from '../pages/ProjectDetail/ProjectDetailPage';
import { MOCK_GEOJSON_FEATURES, MOCK_PROJECTS, MOCK_UNPLACED } from './fixtures';

describe('Routing and ProjectDetailPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('all_projects.json')) {
        return { ok: true, json: async () => MOCK_PROJECTS } as Response;
      }
      if (url.includes('projects.geojson')) {
        return {
          ok: true,
          json: async () => ({ type: 'FeatureCollection', features: MOCK_GEOJSON_FEATURES }),
        } as Response;
      }
      if (url.includes('unplaced_projects.json')) {
        return { ok: true, json: async () => MOCK_UNPLACED } as Response;
      }
      return { ok: false, status: 404 } as Response;
    });
  });

  it('renders Findings, Methodology, About, and 404 routes', async () => {
    render(
      <MemoryRouter initialEntries={['/findings']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(screen.getByRole('heading', { name: /Findings & Reporting/i })).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/methodology']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(screen.getByRole('heading', { name: /Methodology & Sources/i })).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/about']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(screen.getByRole('heading', { name: /About & Contributions/i })).toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/non-existent-route']}>
        <AppRoutes />
      </MemoryRouter>
    );
    expect(screen.getByText(/Page not found/i)).toBeInTheDocument();
  });

  it('renders a known project record and shows honest missing-data labels', async () => {
    render(
      <MemoryRouter initialEntries={['/projects/CAN-BFA-2']}>
        <Routes>
          <Route path="/projects/:id" element={<ProjectDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(
        screen.getByRole('heading', { name: /Bettadahalli – Shivamogga Section/i })
      ).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Not available in current dataset/i).length).toBeGreaterThan(0);
  });

  it('renders a not-found state for unknown project IDs', async () => {
    render(
      <MemoryRouter initialEntries={['/projects/CAN-UNKNOWN-999']}>
        <Routes>
          <Route path="/projects/:id" element={<ProjectDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Project record not found/i)).toBeInTheDocument();
    });
  });
});
