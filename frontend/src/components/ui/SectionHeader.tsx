import type { ReactNode } from 'react';
import { EditorialLabel } from './EditorialLabel';
import styles from './SectionHeader.module.css';

interface SectionHeaderProps {
  title: string;
  code?: string;
  action?: ReactNode;
}

export function SectionHeader({ title, code, action }: SectionHeaderProps) {
  return (
    <div className={styles.sectionHeader}>
      <div>
        <h2 className={styles.title}>{title}</h2>
      </div>
      {code && <EditorialLabel mono>{code}</EditorialLabel>}
      {action}
    </div>
  );
}
