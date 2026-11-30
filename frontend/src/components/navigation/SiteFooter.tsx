import { Link } from 'react-router-dom';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import styles from './SiteFooter.module.css';

export function SiteFooter() {
  const { site } = EDITORIAL_CONTENT;

  return (
    <footer className={styles.footer}>
      <div className={styles.inner}>
        <div>
          <div className={styles.brand}>{site.brand}</div>
          <p className={styles.desc}>
            Open-source public infrastructure register indexing NHAI Karnataka MIS project reports
            for researchers, journalists, students, and citizens.
          </p>
          <p className={styles.metaLine}>Dataset snapshot: {site.snapshotLabel}</p>
        </div>

        <div>
          <div className={styles.colTitle}>Sections</div>
          <ul className={styles.linkList}>
            <li>
              <Link to="/">Overview</Link>
            </li>
            <li>
              <Link to="/map">Interactive Map</Link>
            </li>
            <li>
              <Link to="/register">Project Register</Link>
            </li>
            <li>
              <Link to="/findings">Findings</Link>
            </li>
            <li>
              <Link to="/methodology">Methodology &amp; Sources</Link>
            </li>
            <li>
              <Link to="/about">About &amp; Contributions</Link>
            </li>
          </ul>
        </div>

        <div>
          <div className={styles.colTitle}>Repository &amp; Contact</div>
          <ul className={styles.linkList}>
            <li>
              <a href={site.repoUrl} target="_blank" rel="noopener noreferrer">
                GitHub Repository
              </a>
            </li>
            <li>
              <Link to="/about#contributions">Contribution Guidelines</Link>
            </li>
            <li>
              <a href={site.contactFormUrl} target="_blank" rel="noopener noreferrer">
                Contact &amp; Data Corrections
              </a>
            </li>
          </ul>
        </div>
      </div>

      <div className={styles.bottomBar}>
        <span>{site.licenseSummary}</span>
        <span>Map data &copy; OpenStreetMap contributors · Source: NHAI Public MIS Reports</span>
      </div>
    </footer>
  );
}
