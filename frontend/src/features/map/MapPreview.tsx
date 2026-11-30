import type { ProjectGeoJSONCollection } from '../../types/project';
import styles from './MapPreview.module.css';

interface MapPreviewProps {
  geojson: ProjectGeoJSONCollection | null;
}

// Karnataka bounding box matching map.html
const MIN_LNG = 73.8;
const MAX_LNG = 78.8;
const MIN_LAT = 11.4;
const MAX_LAT = 18.6;
const WIDTH = 360;
const HEIGHT = 420;

function projectCoord(lng: number, lat: number): [number, number] {
  const x = ((lng - MIN_LNG) / (MAX_LNG - MIN_LNG)) * WIDTH;
  const y = HEIGHT - ((lat - MIN_LAT) / (MAX_LAT - MIN_LAT)) * HEIGHT;
  return [x, y];
}

export function MapPreview({ geojson }: MapPreviewProps) {
  const features = geojson?.features ?? [];
  const lines = features.filter((f) => f.geometry.type === 'LineString');
  const points = features.filter((f) => f.geometry.type === 'Point');

  return (
    <figure className={styles.previewBox}>
      <figcaption className={styles.header}>
        <span className={styles.title}>Spatial Snapshot · Karnataka NH Network</span>
        <span className="mono-data" style={{ fontSize: '0.72rem', color: 'var(--color-ink-muted)' }}>
          {features.length} mapped geometries
        </span>
      </figcaption>

      <div className={styles.svgWrap}>
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          className={styles.svg}
          role="img"
          aria-label={`Representative spatial plot of ${features.length} mapped NHAI project alignments and point structures in Karnataka`}
        >
          {/* Subtle survey graticule */}
          {[0.25, 0.5, 0.75].map((ratio) => (
            <g key={ratio}>
              <line
                x1={WIDTH * ratio}
                y1={0}
                x2={WIDTH * ratio}
                y2={HEIGHT}
                stroke="#b8ae9b"
                strokeWidth="0.6"
                strokeDasharray="3 4"
              />
              <line
                x1={0}
                y1={HEIGHT * ratio}
                x2={WIDTH}
                y2={HEIGHT * ratio}
                stroke="#b8ae9b"
                strokeWidth="0.6"
                strokeDasharray="3 4"
              />
            </g>
          ))}

          {/* LineString corridors from projects.geojson */}
          {lines.map((feature) => {
            if (feature.geometry.type !== 'LineString') return null;
            const d = feature.geometry.coordinates
              .map((coord, idx) => {
                const [x, y] = projectCoord(coord[0], coord[1]);
                return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
              })
              .join(' ');
            return (
              <path
                key={feature.properties.project_key}
                d={d}
                fill="none"
                stroke="#455b3a"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                opacity="0.85"
              />
            );
          })}

          {/* Point structures from projects.geojson */}
          {points.map((feature) => {
            if (feature.geometry.type !== 'Point') return null;
            const [x, y] = projectCoord(
              feature.geometry.coordinates[0],
              feature.geometry.coordinates[1]
            );
            return (
              <circle
                key={feature.properties.project_key}
                cx={x}
                cy={y}
                r="3"
                fill="#455b3a"
                stroke="#f4f0e7"
                strokeWidth="0.8"
              />
            );
          })}
        </svg>
      </div>

      <div className={styles.caption}>
        <span>{lines.length} corridor lines · {points.length} point structures</span>
        <span>Approximate OSM chainage interpolation</span>
      </div>
    </figure>
  );
}
