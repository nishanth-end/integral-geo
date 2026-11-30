import styles from './MapLegend.module.css';

export function MapLegend() {
  return (
    <section className={styles.legend} aria-label="Map legend">
      <div className={styles.title}>Survey Legend</div>
      <div className={styles.items}>
        <div className={styles.item}>
          <span className={styles.lineSwatch} aria-hidden="true" />
          <span>Mapped corridor (approx. chainage line)</span>
        </div>
        <div className={styles.item}>
          <span className={styles.pointSwatch} aria-hidden="true" />
          <span>Mapped point structure (approx.)</span>
        </div>
        <div className={styles.item}>
          <span className={styles.unplacedSwatch} aria-hidden="true" />
          <span>Unplaced record (not on map)</span>
        </div>
        <div className={styles.item}>
          <span className={styles.flaggedSwatch} aria-hidden="true" />
          <span>Flagged for review (pre-2010 NH)</span>
        </div>
      </div>
      <p className={styles.disclaimer}>
        Map placement indicates approximate OSM chainage interpolation only; it does not verify
        physical construction or project status.
      </p>
    </section>
  );
}
