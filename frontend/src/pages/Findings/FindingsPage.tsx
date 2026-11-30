import { Link } from 'react-router-dom';
import { EmptyState } from '../../components/feedback/FeedbackStates';
import { PageHeader } from '../../components/ui/PageHeader';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import styles from './FindingsPage.module.css';

export function FindingsPage() {
  const { pageIntro, emptyTitle, emptyBody } = EDITORIAL_CONTENT.findings;

  return (
    <div className={styles.page}>
      <PageHeader
        kicker="Reporting Desk · Analytical Notes"
        title="Findings & Reporting"
        lead={pageIntro}
        meta={
          <>
            <span>Published notes: 0</span>
            <span>Snapshot: {EDITORIAL_CONTENT.site.snapshotLabel}</span>
          </>
        }
      />

      <EmptyState
        title={emptyTitle}
        message={emptyBody}
        action={
          <div style={{ display: 'flex', gap: 'var(--space-4)', fontSize: 'var(--text-sm)' }}>
            <Link to="/register" style={{ textDecoration: 'underline', textUnderlineOffset: '3px' }}>
              Browse Project Register &rarr;
            </Link>
            <Link to="/map" style={{ textDecoration: 'underline', textUnderlineOffset: '3px' }}>
              Open Interactive Map &rarr;
            </Link>
          </div>
        }
      />
    </div>
  );
}
