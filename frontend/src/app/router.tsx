import { useEffect } from 'react';
import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
import { EmptyState } from '../components/feedback/FeedbackStates';
import { AboutPage } from '../pages/About/AboutPage';
import { FindingsPage } from '../pages/Findings/FindingsPage';
import { HomePage } from '../pages/Home/HomePage';
import { MapPage } from '../pages/Map/MapPage';
import { MethodologyPage } from '../pages/Methodology/MethodologyPage';
import { ProjectDetailPage } from '../pages/ProjectDetail/ProjectDetailPage';
import { RegisterPage } from '../pages/Register/RegisterPage';

const ROUTE_TITLES: Array<{ match: (path: string) => boolean; title: string }> = [
  { match: (p) => p === '/', title: 'Integral Geo — Public Infrastructure Tracker' },
  { match: (p) => p === '/map', title: 'Interactive Map — Integral Geo' },
  { match: (p) => p === '/register', title: 'Project Register — Integral Geo' },
  { match: (p) => p.startsWith('/projects/'), title: 'Project Record — Integral Geo' },
  { match: (p) => p === '/findings', title: 'Findings & Reporting — Integral Geo' },
  { match: (p) => p === '/methodology', title: 'Methodology & Sources — Integral Geo' },
  { match: (p) => p === '/about', title: 'About & Contributions — Integral Geo' },
];

function DocumentTitleSync() {
  const { pathname } = useLocation();

  useEffect(() => {
    const entry = ROUTE_TITLES.find((r) => r.match(pathname));
    document.title = entry ? entry.title : 'Integral Geo — Public Infrastructure Tracker';
  }, [pathname]);

  return null;
}

function NotFoundPage() {
  return (
    <EmptyState
      title="Page not found"
      message="The requested route does not exist in this application."
      action={<Link to="/">Return to Overview &rarr;</Link>}
    />
  );
}

export function AppRoutes() {
  return (
    <>
      <DocumentTitleSync />
      <Routes>
        <Route
          path="/"
          element={
            <AppLayout width="contained">
              <HomePage />
            </AppLayout>
          }
        />
        <Route
          path="/map"
          element={
            <AppLayout width="wide">
              <MapPage />
            </AppLayout>
          }
        />
        <Route
          path="/register"
          element={
            <AppLayout width="wide">
              <RegisterPage />
            </AppLayout>
          }
        />
        <Route
          path="/projects/:id"
          element={
            <AppLayout width="contained">
              <ProjectDetailPage />
            </AppLayout>
          }
        />
        <Route
          path="/findings"
          element={
            <AppLayout width="contained">
              <FindingsPage />
            </AppLayout>
          }
        />
        <Route
          path="/methodology"
          element={
            <AppLayout width="contained">
              <MethodologyPage />
            </AppLayout>
          }
        />
        <Route
          path="/about"
          element={
            <AppLayout width="contained">
              <AboutPage />
            </AppLayout>
          }
        />
        {/* Legacy static HTML route redirects */}
        <Route path="/index.html" element={<Navigate to="/" replace />} />
        <Route path="/map.html" element={<Navigate to="/map" replace />} />
        <Route path="/data.html" element={<Navigate to="/register" replace />} />
        <Route path="/sources.html" element={<Navigate to="/methodology" replace />} />
        <Route
          path="*"
          element={
            <AppLayout width="contained">
              <NotFoundPage />
            </AppLayout>
          }
        />
      </Routes>
    </>
  );
}
