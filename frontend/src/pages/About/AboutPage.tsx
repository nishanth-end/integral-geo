import { PageHeader } from '../../components/ui/PageHeader';
import { SectionHeader } from '../../components/ui/SectionHeader';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import styles from './AboutPage.module.css';

export function AboutPage() {
  const { about, site } = EDITORIAL_CONTENT;
  const { maintainer } = about;

  return (
    <div className={styles.page}>
      <PageHeader
        kicker="Open-Source Public-Interest Initiative"
        title="About & Contributions"
        lead="Why Integral Geo exists, what the current dataset covers, who maintains it, and how contributors can help."
        meta={
          <>
            <span>Code License: GNU GPL-3.0</span>
            <span>Snapshot: {site.snapshotLabel}</span>
          </>
        }
      />

      <section className={styles.section} aria-label="Project mission">
        <SectionHeader title="Project Overview &amp; Mission" />
        {about.mission.map((paragraph, idx) => (
          <p key={idx} className="editorial-prose">
            {paragraph}
          </p>
        ))}
      </section>

      <section className={styles.section} aria-label="Project scope">
        <SectionHeader title="Current Scope &amp; Boundaries" />
        {about.scope.map((paragraph, idx) => (
          <p key={idx} className="editorial-prose">
            {paragraph}
          </p>
        ))}
      </section>

      <section className={styles.section} aria-label="Maintainers">
        <SectionHeader title="Project Maintainer" />
        <p className="editorial-prose">{maintainer.bio}</p>

        <div className={styles.linksBox}>
          <div className={styles.linkRow}>
            <strong>Maintainer</strong>
            <span>{maintainer.name}</span>
          </div>
          <div className={styles.linkRow}>
            <strong>GitHub</strong>
            <a href={maintainer.githubUrl} target="_blank" rel="noopener noreferrer">
              {maintainer.githubHandle}
            </a>
          </div>
          <div className={styles.linkRow}>
            <strong>LinkedIn</strong>
            <a href={maintainer.linkedinUrl} target="_blank" rel="noopener noreferrer">
              {maintainer.linkedinHandle}
            </a>
          </div>
          <div className={styles.linkRow}>
            <strong>Substack</strong>
            <a href={maintainer.substackUrl} target="_blank" rel="noopener noreferrer">
              {maintainer.substackHandle}
            </a>
          </div>
          <div className={styles.linkRow}>
            <strong>Contact Form</strong>
            <a href={maintainer.contactFormUrl} target="_blank" rel="noopener noreferrer">
              Send feedback or corrections &rarr;
            </a>
          </div>
        </div>
      </section>

      <section id="contributions" className={styles.section} aria-label="How to contribute">
        <SectionHeader title="Contributing to Integral Geo" code="CONTRIBUTING.MD" />
        <p className="editorial-prose">
          Integral Geo is open-source under GPL-3.0. Instructions for geocoding contributions,
          schema contracts, and verification checks are documented in{' '}
          <code className="mono-data">CONTRIBUTING.md</code> in the repository root.
        </p>

        <div className={styles.linksBox}>
          <div className={styles.linkRow}>
            <strong>Source Repository</strong>
            <a href={site.repoUrl} target="_blank" rel="noopener noreferrer">
              {site.repoUrl}
            </a>
          </div>
          <div className={styles.linkRow}>
            <strong>Bug Reports &amp; Feature Requests</strong>
            <a href={`${site.repoUrl}/issues`} target="_blank" rel="noopener noreferrer">
              GitHub Issues &rarr;
            </a>
          </div>
          <div className={styles.linkRow}>
            <strong>Pull Requests &amp; Geocoding Guide</strong>
            <span className="mono-data">CONTRIBUTING.md (repository root)</span>
          </div>
        </div>
      </section>

      <section className={styles.section} aria-label="Potential contribution areas">
        <SectionHeader title="Potential Contribution Areas" />
        <p className="editorial-prose">
          These categories outline technical and research areas where open-source contributions are
          especially helpful:
        </p>
        <div className={styles.contribGrid}>
          {about.contributionAreas.map((item) => (
            <div key={item.area} className={styles.contribItem}>
              <h3>{item.area}</h3>
              <p>{item.description}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
