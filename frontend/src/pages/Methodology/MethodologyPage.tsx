import { Divider } from '../../components/ui/Divider';
import { PageHeader } from '../../components/ui/PageHeader';
import { SectionHeader } from '../../components/ui/SectionHeader';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import { getDataAssetUrl } from '../../services/api';
import styles from './MethodologyPage.module.css';

export function MethodologyPage() {
  const { sections, sourceDocuments } = EDITORIAL_CONTENT.methodology;

  return (
    <div className={styles.page}>
      <PageHeader
        kicker="Research Documentation · Methods & Sources"
        title="Methodology & Sources"
        lead="Documentation of the primary NHAI MIS source documents, extraction scripts, approximate geocoding pipeline, audit classifications, and known dataset limitations."
        meta={
          <>
            <span>Snapshot: {EDITORIAL_CONTENT.site.snapshotLabel}</span>
            <span>Code License: GNU GPL-3.0</span>
          </>
        }
      />

      {sections.map((section) => (
        <section key={section.id} id={section.id} className={styles.section}>
          <SectionHeader title={section.title} />
          {section.paragraphs.map((text, idx) => (
            <p key={idx} className="editorial-prose">
              {text}
            </p>
          ))}
        </section>
      ))}

      <Divider variant="double" />

      <section className={styles.section} aria-label="Archived primary source PDFs">
        <SectionHeader title="Latest Archived Source Documents (October 2026)" code="NHAI MIS PDFS" />
        <p className="editorial-prose">
          Direct copies of the latest October 2026 (FY 2026-27) NHAI Monthly Information System
          (MIS) PDFs from the v4 archive, staged in{' '}
          <code className="mono-data">frontend/data/sources/</code>.
        </p>

        <div className={styles.docsGrid}>
          {sourceDocuments.map((doc) => (
            <article key={doc.id} className={styles.docCard}>
              <div>
                <div className={styles.docCategory}>{doc.category}</div>
                <h3 className={styles.docTitle}>{doc.title}</h3>
                <table className={styles.metaList}>
                  <tbody>
                    <tr>
                      <th>Report Date</th>
                      <td>{doc.reportDate}</td>
                    </tr>
                    <tr>
                      <th>Jurisdiction</th>
                      <td>{doc.jurisdiction}</td>
                    </tr>
                    <tr>
                      <th>Snapshot Rows</th>
                      <td>{doc.extractedRowsLabel}</td>
                    </tr>
                    <tr>
                      <th>File Size</th>
                      <td>{doc.fileSize}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <a
                href={getDataAssetUrl(doc.relativePath)}
                download
                className={styles.downloadLink}
              >
                Download Source PDF &darr;
              </a>
            </article>
          ))}
        </div>
      </section>

      <section className={styles.section} aria-label="Schema v4 longitudinal dataset">
        <SectionHeader title="Schema v4 Longitudinal Database &amp; Geocoding Seed" code="SCHEMA V4" />
        <div className={styles.dbBox}>
          <div className={styles.dbHeader}>
            <div>
              <div className="mono-data" style={{ fontSize: '1.05rem', fontWeight: 600 }}>
                data/nhai_karnataka_v4.db
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
                SQLite 3 · 9,653 snapshots · 303 monthly PDFs · 294 canonical projects · 455 entities
              </div>
            </div>
            <a
              href={`${EDITORIAL_CONTENT.site.repoUrl}/blob/main/CONTRIBUTING.md`}
              target="_blank"
              rel="noopener noreferrer"
              className={styles.downloadLink}
            >
              Read v4 Geocoding Guide &rarr;
            </a>
          </div>

          <p className="editorial-prose">
            The v4 database and lightweight 294-project geocoding seed (
            <code className="mono-data">data/geocoding_seed.csv</code> and{' '}
            <code className="mono-data">data/geocoding_seed.json</code>) live in the main
            repository alongside <code className="mono-data">schema/schema_v4.sql</code>.
          </p>

          <div className={styles.schemaLinks}>
            <a
              href={`${EDITORIAL_CONTENT.site.repoUrl}/blob/main/schema/schema_v4.sql`}
              target="_blank"
              rel="noopener noreferrer"
            >
              View Schema v4 DDL (schema_v4.sql) &rarr;
            </a>
            <a
              href={`${EDITORIAL_CONTENT.site.repoUrl}/blob/main/data/geocoding_seed.csv`}
              target="_blank"
              rel="noopener noreferrer"
            >
              View Geocoding Seed (CSV) &rarr;
            </a>
            <a
              href={`${EDITORIAL_CONTENT.site.repoUrl}/blob/main/scripts/parse_nhai_unified.py`}
              target="_blank"
              rel="noopener noreferrer"
            >
              View Unified Parser (parse_nhai_unified.py) &rarr;
            </a>
          </div>
        </div>
      </section>

      <section className={styles.section} aria-label="Compiled SQLite database">
        <SectionHeader title="Archived Web Snapshot Database (Schema v3)" code="SCHEMA V3" />
        <div className={styles.dbBox}>
          <div className={styles.dbHeader}>
            <div>
              <div className="mono-data" style={{ fontSize: '1.05rem', fontWeight: 600 }}>
                nhai_karnataka_v3.db
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
                SQLite 3 · 2.8 MB · August 2026 snapshot exported to frontend register
              </div>
            </div>
            <a
              href={getDataAssetUrl('sources/nhai_karnataka_v3.db')}
              download
              className={styles.downloadLink}
            >
              Download Database (.db) &darr;
            </a>
          </div>

          <div className={styles.schemaLinks}>
            <a href={getDataAssetUrl('sources/schema.sql')} download>
              Download SQLite DDL (schema.sql) &rarr;
            </a>
            <a href={getDataAssetUrl('sources/NHAI_Tracker_Schema_v3.docx')} download>
              Download Schema Documentation (.docx) &rarr;
            </a>
          </div>
        </div>
      </section>

      <section id="license-and-reuse" className={styles.section}>
        <SectionHeader title="Section H — License and Reuse" code="GPL-3.0 / ODBL" />
        <div className={styles.licenseBlock}>
          <p className="editorial-prose">
            <strong>Application &amp; Pipeline Code:</strong> Released under the{' '}
            <strong>GNU General Public License v3.0 (GPL-3.0)</strong> as specified in the
            repository <code className="mono-data">LICENSE</code> file.
          </p>
          <p className="editorial-prose">
            <strong>Compiled Dataset &amp; Attribution:</strong> Structured database exports are
            documented under the <strong>Open Database License (ODbL v1.0)</strong> and{' '}
            <strong>Database Contents License (DbCL v1.0)</strong>, with source attribution to the
            National Highways Authority of India (NHAI) public MIS reports and cartographic base
            tiles &copy; OpenStreetMap contributors.
          </p>
        </div>
      </section>
    </div>
  );
}
