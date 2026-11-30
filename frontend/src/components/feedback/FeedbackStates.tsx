import type { ReactNode } from 'react';
import { Button } from '../ui/Button';
import styles from './FeedbackStates.module.css';

interface LoadingStateProps {
  label?: string;
}

export function LoadingState({ label = 'Loading dataset records...' }: LoadingStateProps) {
  return (
    <div className={styles.box} role="status" aria-live="polite">
      <div className={styles.title}>Loading</div>
      <p className={styles.message}>{label}</p>
    </div>
  );
}

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export function ErrorState({
  title = 'Unable to load records',
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <div className={`${styles.box} ${styles.error}`} role="alert">
      <div className={styles.title}>{title}</div>
      <p className={styles.message}>{message}</p>
      {onRetry && (
        <Button onClick={onRetry} variant="default">
          Retry request
        </Button>
      )}
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  message: string;
  action?: ReactNode;
}

export function EmptyState({ title, message, action }: EmptyStateProps) {
  return (
    <div className={styles.box}>
      <div className={styles.title}>{title}</div>
      <p className={styles.message}>{message}</p>
      {action}
    </div>
  );
}
