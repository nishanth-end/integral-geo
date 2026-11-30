import { Link } from 'react-router-dom';
import { StatusLabel } from '../../components/ui/StatusLabel';
import type { ProjectFeatureProperties, UnplacedProject } from '../../types/project';
import { formatChainage, formatLanes } from '../../utils/formatters';
import { isPre2010Flagged } from './mapFilters';
import styles from './SelectedProjectPanel.module.css';

export type SelectedMapRecord =
  | { kind: 'mapped'; data: ProjectFeatureProperties }
  | { kind: 'unplaced'; data: UnplacedProject };

interface SelectedProjectPanelProps {
  selected: SelectedMapRecord;
  onClose: () => void;
}

export function SelectedProjectPanel({ selected, onClose }: SelectedProjectPanelProps) {
  const data = selected.data;
  const recordId = data.canonical_project_id || data.project_key;

  return (
    <section className={styles.panel} aria-label="Selected project details">
      <div className={styles.topRow}>
        <span className={styles.nhBadge}>{data.nh_number || 'NO-NH'}</span>
        <button type="button" className={styles.closeBtn} onClick={onClose}>
          Clear selection
        </button>
      </div>

      <h2 className={styles.title}>{data.corridor_name || 'Untitled Highway Section'}</h2>

      <div>
        {selected.kind === 'mapped' ? (
          <StatusLabel tone="mapped" label="Mapped (approx. OSM interpolation)" />
        ) : isPre2010Flagged(selected.data) ? (
          <StatusLabel tone="flagged" label="Flagged: Pre-2010 NH numbering" />
        ) : (
          <StatusLabel tone="unplaced" label="Unplaced in map geometry" />
        )}
      </div>

      <table className={styles.metaTable}>
        <tbody>
          <tr>
            <th>Canonical ID</th>
            <td className="mono-data">{data.canonical_project_id}</td>
          </tr>
          <tr>
            <th>Audit Key</th>
            <td className="mono-data">{data.project_key}</td>
          </tr>
          <tr>
            <th>MIS Stage</th>
            <td>{data.status}</td>
          </tr>
          <tr>
            <th>Chainage</th>
            <td className="mono-data">
              {formatChainage(data.chainage_start_km, data.chainage_end_km)}
            </td>
          </tr>
          <tr>
            <th>Contractor</th>
            <td>{data.contractor_raw || 'Not available in current dataset'}</td>
          </tr>
          {selected.kind === 'mapped' && (
            <>
              <tr>
                <th>Package / Lanes</th>
                <td>
                  {selected.data.package_label || 'Not specified'} (
                  {formatLanes(selected.data.lanes_min, selected.data.lanes_max)})
                </td>
              </tr>
              <tr>
                <th>Geocode Method</th>
                <td className="mono-data">
                  {selected.data.geocode_method || 'Not recorded'} (
                  {selected.data.geocode_confidence || 'approximate'})
                </td>
              </tr>
            </>
          )}
          {selected.kind === 'unplaced' && (
            <tr>
              <th>Unplaced Reason</th>
              <td>{selected.data.reason}</td>
            </tr>
          )}
          <tr>
            <th>Source PDF</th>
            <td className="mono-data">{data.source_document}</td>
          </tr>
        </tbody>
      </table>

      <div>
        <Link
          to={`/projects/${encodeURIComponent(recordId)}`}
          className={styles.recordLink}
        >
          Open Full Project Record &rarr;
        </Link>
      </div>
    </section>
  );
}
