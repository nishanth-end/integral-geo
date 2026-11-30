import { useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { ErrorState, LoadingState } from '../../components/feedback/FeedbackStates';
import { Divider } from '../../components/ui/Divider';
import { EditorialLabel } from '../../components/ui/EditorialLabel';
import { SectionHeader } from '../../components/ui/SectionHeader';
import { StatusLabel } from '../../components/ui/StatusLabel';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import { MapPreview } from '../../features/map/MapPreview';
import { useAsyncData } from '../../hooks/useAsyncData';
import {
  computeDatasetStats,
  getAllProjects,
  getProjectsGeoJSON,
} from '../../services/projectService';
import styles from './HomePage.module.css';

export function HomePage() {
  const fetchOverviewData = useCallback(async (signal: AbortSignal) => {
    const [projects, geojson] = await Promise.all([
      getAllProjects(signal),
      getProjectsGeoJSON(signal),
    ]);
    return { projects, geojson };
  }, []);

  const { data, loading, error, reload } = useAsyncData(fetchOverviewData);

  const stats = useMemo(
    () => (data ? computeDatasetStats(data.projects) : null),
    [data]
  );

  const { home, site } = EDITORIAL_CONTENT;

  return (
    <div className={styles.page}>
      <section className={styles.hero} aria-label="Project overview">
        <div className={styles.metaLine}>
          <EditorialLabel>{site.kicker}</EditorialLabel>
          <span aria-hidden="true">·</span>
          <span>Snapshot: {site.snapshotLabel}</span>
          <span aria-hidden="true">·</span>
          <span>Status: In active development</span>
        </div>

        <h1>{home.headline}</h1>

        {home.introduction.map((paragraph, idx) => (
          <p key={idx} className="editorial-prose">
            {paragraph}
          </p>
        ))}

        <div className={styles.heroActions}>
          <Link to="/map" className={`${styles.actionLink} ${styles.actionPrimary}`}>
            Open Interactive Survey Map &rarr;
          </Link>
          <Link to="/register" className={styles.actionLink}>
            Browse Project Register &rarr;
          </Link>
        </div>
      </section>

      <section aria-label="Dataset coverage snapshot">
        <SectionHeader title="Dataset Snapshot" code="AUG-2026 · NHAI MIS" />

        {loading && <LoadingState label="Computing dataset coverage from all_projects.json..." />}
        {error && <ErrorState message={error} onRetry={reload} />}

        {stats && (
          <>
            <div className={styles.snapshotGrid}>
              <div className={styles.statCell}>
                <span className={styles.statLabel}>Total Records</span>
                <span className={styles.statValue}>{stats.total}</span>
                <span className={styles.statNote}>
                  Across {Object.keys(stats.stageCounts).length} MIS report stages
                </span>
              </div>

              <div className={styles.statCell}>
                <span className={styles.statLabel}>Mapped on Grid</span>
                <span className={styles.statValue}>{stats.mapped}</span>
                <div className={styles.statNote}>
                  <StatusLabel tone="mapped" label="Approximate geometry" />
                </div>
              </div>

              <div className={styles.statCell}>
                <span className={styles.statLabel}>Unplaced Records</span>
                <span className={styles.statValue}>{stats.unplacedOther}</span>
                <div className={styles.statNote}>
                  <StatusLabel tone="unplaced" label="Missing chainage / NH / OSM" />
                </div>
              </div>

              <div className={styles.statCell}>
                <span className={styles.statLabel}>Flagged for Review</span>
                <span className={styles.statValue}>{stats.flaggedPre2010}</span>
                <div className={styles.statNote}>
                  <StatusLabel tone="flagged" label="Pre-2010 NH numbering" />
                </div>
              </div>
            </div>

            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-secondary)' }}>
              {home.datasetCoverageNote}
            </p>
          </>
        )}
      </section>

      <Divider variant="single" />

      <section className={styles.splitFeature} aria-label="Map and register entry points">
        <div className={styles.featureCopy}>
          <SectionHeader title="Interactive Survey Map & Register" code="EXPLORE RECORDS" />
          <p className="editorial-prose">{home.registerDescription}</p>

          <div className={styles.heroActions}>
            <Link to="/map" className={styles.actionLink}>
              Explore Map View &rarr;
            </Link>
            <Link to="/register" className={styles.actionLink}>
              Search Full Register &rarr;
            </Link>
          </div>
        </div>

        <MapPreview geojson={data?.geojson ?? null} />
      </section>

      <Divider variant="single" />

      <section className={styles.twoCol} aria-label="Findings and methodology">
        <div>
          <SectionHeader title="Featured Reporting" code="UNPUBLISHED" />
          <p className="editorial-prose">{home.featuredFindingNote}</p>
          <div style={{ marginTop: 'var(--space-3)' }}>
            <Link to="/findings" className={styles.textLink}>
              View Findings &amp; Reporting Desk &rarr;
            </Link>
          </div>
        </div>

        <div>
          <SectionHeader title="Sources &amp; Methodology" code="DOCUMENTATION" />
          <ul className={styles.summaryList}>
            <li className={styles.summaryItem}>
              <h3>Primary Source Material</h3>
              <p>
                Extracted from four August 2026 NHAI Monthly Information System (MIS) PDF reports
                covering Karnataka.
              </p>
            </li>
            <li className={styles.summaryItem}>
              <h3>Approximate Spatial Placement</h3>
              <p>
                Geometries are interpolated along OpenStreetMap highway lines from reported
                chainages; map placement does not verify physical construction progress.
              </p>
            </li>
            <li className={styles.summaryItem}>
              <h3>Visible Limitations</h3>
              <p>
                Records missing chainages, NH numbers, or OSM matches remain in the unplaced
                register with explicit reasons rather than being guessed.
              </p>
            </li>
          </ul>
          <div style={{ marginTop: 'var(--space-4)' }}>
            <Link to="/methodology" className={styles.textLink}>
              Read Full Methodology &amp; Download Sources &rarr;
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
