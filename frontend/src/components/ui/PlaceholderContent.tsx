import type { EditorialPlaceholderSpec } from '../../content/editorialContent';
import styles from './PlaceholderContent.module.css';

interface PlaceholderContentProps {
  spec: EditorialPlaceholderSpec;
  compact?: boolean;
  showExample?: boolean;
  className?: string;
}

export function PlaceholderContent({
  spec,
  compact = false,
  showExample = true,
  className = '',
}: PlaceholderContentProps) {
  return (
    <aside
      className={`${styles.placeholder} ${compact ? styles.compact : ''} ${className}`.trim()}
      aria-label={`Editorial placeholder: ${spec.label}`}
    >
      <div className={styles.headerRow}>
        <span className={styles.draftTag}>Editorial Placeholder</span>
        <span className={styles.keyLabel}>[{spec.label}]</span>
      </div>
      <p className={styles.guidance}>{spec.guidance}</p>
      {showExample && (
        <div className={styles.exampleBlock}>
          <span className={styles.examplePrefix}>Example copy structure</span>
          {spec.example}
        </div>
      )}
      <p className={styles.avoid}>
        <strong>Avoid:</strong> {spec.avoid}
      </p>
    </aside>
  );
}
