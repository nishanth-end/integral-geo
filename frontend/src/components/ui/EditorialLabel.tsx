import type { ReactNode } from 'react';
import styles from './EditorialLabel.module.css';

interface EditorialLabelProps {
  children: ReactNode;
  mono?: boolean;
  className?: string;
}

export function EditorialLabel({ children, mono = false, className = '' }: EditorialLabelProps) {
  return (
    <span className={`${styles.label} ${mono ? styles.mono : ''} ${className}`.trim()}>
      {children}
    </span>
  );
}
