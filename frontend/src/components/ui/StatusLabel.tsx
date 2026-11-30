import styles from './StatusLabel.module.css';

export type StatusTone = 'mapped' | 'unplaced' | 'flagged' | 'neutral';

interface StatusLabelProps {
  tone?: StatusTone;
  label: string;
  className?: string;
}

export function StatusLabel({ tone = 'neutral', label, className = '' }: StatusLabelProps) {
  return (
    <span className={`${styles.badge} ${styles[tone]} ${className}`.trim()}>
      <span className={styles.marker} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
