import { useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState, ErrorState, LoadingState } from '../../components/feedback/FeedbackStates';
import { Breadcrumbs } from '../../components/ui/Breadcrumbs';
import { StatusLabel } from '../../components/ui/StatusLabel';
import { getGeocodeTone } from '../../utils/geocodeTone';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import { useAsyncData } from '../../hooks/useAsyncData';
import { getDataAssetUrl } from '../../services/api';
import { getProjectById } from '../../services/projectService';
import { formatChainage, formatCostCr, formatLanes } from '../../utils/formatters';
import styles from './ProjectDetailPage.module.css';

export function ProjectDetailPage() {
  const { id = '' } = useParams<{ id: string }>();

  const fetcher = useCallback(
    (signal: AbortSignal) => getProjectById(id, signal),
    [id]
  );

  const { data: project, loading, error, reload } = useAsyncData(fetcher);

  if (loading) {
    return <LoadingState label={`Loading project record ${id}...`} />;
  }

  if (error) {
    return <ErrorState message={error} onRetry={reload} />;
  }

  if (!project) {
    return (
      <div className={styles.page}>
        <Breadcrumbs
          items={[
            { label: 'Overview', to: '/' },
            { label: 'Register', to: '/register' },
            { label: id || 'Unknown Record' },
          ]}
        />
        <EmptyState
          title="Project record not found"
          message={`No record matching "${id}" was found in the August 2026 Karnataka snapshot.`}
          action={
            <div className={styles.actions}>
              <Link to="/register">Return to Project Register &rarr;</Link>
              <Link to="/map">Open Interactive Map &rarr;</Link>
            </div>
          }
        />
      </div>
    );
  }

  const hasCoords =
    project.lat_start !== null &&
    project.lng_start !== null;

  return (
    <div className={styles.page}>
      <Breadcrumbs
        items={[
          { label: 'Overview', to: '/' },
          { label: 'Register', to: '/register' },
          { label: project.canonical_project_id },
        ]}
      />

      <article className={styles.recordSheet}>
        <header className={styles.recordHeader}>
          <div className={styles.idStrip}>
            <span className={styles.nhTag}>{project.nh_number || 'NO-NH'}</span>
            <span>Canonical ID: {project.canonical_project_id}</span>
            <span aria-hidden="true">·</span>
            <span>Audit Key: {project.project_key}</span>
          </div>

          <h1>{project.corridor_name || 'Untitled Highway Section'}</h1>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-3)', alignItems: 'center' }}>
            <StatusLabel
              tone={getGeocodeTone(project.geocode_status)}
              label={project.geocode_status}
            />
            <span className="mono-data" style={{ fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
              MIS Stage: {project.source_document_label || project.status}
            </span>
          </div>
        </header>

        <div className={styles.grid}>
          <section aria-label="Highway and alignment details">
            <h2 className={styles.sectionTitle}>Route &amp; Alignment (Reported)</h2>
            <table className={styles.kvTable}>
              <tbody>
                <tr>
                  <th>Highway (NH)</th>
                  <td className="mono-data">
                    {project.nh_numbers.length > 0
                      ? project.nh_numbers.join(', ')
                      : project.nh_number || <span className={styles.missing}>Not available in current dataset</span>}
                  </td>
                </tr>
                <tr>
                  <th>State</th>
                  <td>{project.state_raw || <span className={styles.missing}>Not available in current dataset</span>}</td>
                </tr>
                <tr>
                  <th>Chainage</th>
                  <td className="mono-data">
                    {formatChainage(project.chainage_start_km, project.chainage_end_km)}
                  </td>
                </tr>
                <tr>
                  <th>Reported Length</th>
                  <td className="mono-data">
                    {project.total_length_km !== null
                      ? `${project.total_length_km} km`
                      : <span className={styles.missing}>Not available in current dataset</span>}
                  </td>
                </tr>
                <tr>
                  <th>Package / Lanes</th>
                  <td>
                    {project.package_label || 'Not specified'} ·{' '}
                    {formatLanes(project.lanes_min, project.lanes_max)}
                  </td>
                </tr>
                <tr>
                  <th>Paved Shoulder</th>
                  <td>
                    {project.has_paved_shoulder === true
                      ? 'Yes (reported)'
                      : project.has_paved_shoulder === false
                        ? 'No / not indicated'
                        : <span className={styles.missing}>Not available in current dataset</span>}
                  </td>
                </tr>
              </tbody>
            </table>
          </section>

          <section aria-label="Contract and entity details">
            <h2 className={styles.sectionTitle}>Entity &amp; Contract Metadata</h2>
            <table className={styles.kvTable}>
              <tbody>
                <tr>
                  <th>MIS Report Stage</th>
                  <td>{project.status}</td>
                </tr>
                <tr>
                  <th>Entity Role</th>
                  <td>{project.entity_role || <span className={styles.missing}>Not listed</span>}</td>
                </tr>
                <tr>
                  <th>Contractor / Entity</th>
                  <td>
                    {project.contractors_display || (
                      <span className={styles.missing}>Not available in current dataset</span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Contract Mode</th>
                  <td>{project.mode || <span className={styles.missing}>Not available in current dataset</span>}</td>
                </tr>
                <tr>
                  <th>Reported Cost</th>
                  <td className="mono-data">{formatCostCr(project.cost_cr)}</td>
                </tr>
                <tr>
                  <th>Snapshot Date</th>
                  <td className="mono-data">{EDITORIAL_CONTENT.site.snapshotLabel}</td>
                </tr>
              </tbody>
            </table>
          </section>
        </div>

        <div className={styles.grid}>
          <section aria-label="Geographic and audit notes">
            <h2 className={styles.sectionTitle}>Geographic Representation &amp; Audit Notes</h2>
            <table className={styles.kvTable}>
              <tbody>
                <tr>
                  <th>Status Category</th>
                  <td>{project.status_category}</td>
                </tr>
                <tr>
                  <th>Geocode Status</th>
                  <td>{project.geocode_status}</td>
                </tr>
                <tr>
                  <th>Geocode Method</th>
                  <td className="mono-data">
                    {project.geocode_method || (
                      <span className={styles.missing}>Location not established from available source material</span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Confidence</th>
                  <td>
                    {project.geocode_confidence || (
                      <span className={styles.missing}>Awaiting review / not placed</span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Coordinates</th>
                  <td className="mono-data">
                    {hasCoords
                      ? `${project.lat_start?.toFixed(5)}, ${project.lng_start?.toFixed(5)}${
                          project.lat_end !== null && project.lng_end !== null
                            ? ` → ${project.lat_end.toFixed(5)}, ${project.lng_end.toFixed(5)}`
                            : ''
                        }`
                      : 'Location not established from available source material.'}
                  </td>
                </tr>
              </tbody>
            </table>
          </section>

          <section aria-label="Source document references">
            <h2 className={styles.sectionTitle}>Source Document Reference</h2>
            <table className={styles.kvTable}>
              <tbody>
                <tr>
                  <th>Source PDF</th>
                  <td className="mono-data">{project.source_document}</td>
                </tr>
                <tr>
                  <th>Report Category</th>
                  <td>{project.source_document_label}</td>
                </tr>
                <tr>
                  <th>Download Source</th>
                  <td>
                    <a
                      href={getDataAssetUrl(`sources/${project.source_document}`)}
                      download
                    >
                      Download {project.source_document} &darr;
                    </a>
                  </td>
                </tr>
              </tbody>
            </table>
          </section>
        </div>

        <section className={styles.caveatBox} aria-label="Record caveats">
          <strong>Record Caveats &amp; Interpretation</strong>
          <p>
            Fields shown above are extracted from the August 2026 NHAI MIS PDF reports. Missing
            values indicate that the information was not present or could not be reliably parsed
            from the source table; they do not establish project irregularity. Where coordinates are
            present, they represent approximate OpenStreetMap chainage interpolation rather than
            an official engineering survey or verified physical construction status.
          </p>
        </section>

        <div className={styles.actions}>
          <Link to="/register">&larr; Back to Project Register</Link>
          <Link to="/map">View on Interactive Map &rarr;</Link>
          <Link to="/methodology">Read Methodology &amp; Caveats &rarr;</Link>
        </div>
      </article>
    </div>
  );
}
