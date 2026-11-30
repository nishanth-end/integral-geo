import type { ReactNode } from 'react';
import { EditorialLabel } from './EditorialLabel';
import styles from './PageHeader.module.css';

interface PageHeaderProps {
  kicker?: string;
  title: string;
  lead?: string;
  meta?: ReactNode;
}

export function PageHeader({ kicker, title, lead, meta }: PageHeaderProps) {
  return (
    <header className={styles.pageHeader}>
      {kicker && (
        <div className={styles.kicker}>
          <EditorialLabel>{kicker}</EditorialLabel>
        </div>
      )}
      <h1 className={styles.title}>{title}</h1>
      {lead && <p className={`editorial-prose ${styles.lead}`}>{lead}</p>}
      {meta && <div className={styles.meta}>{meta}</div>}
    </header>
  );
}
