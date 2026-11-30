import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { EDITORIAL_CONTENT } from '../../content/editorialContent';
import styles from './SiteHeader.module.css';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', end: true },
  { to: '/map', label: 'Map', end: false },
  { to: '/register', label: 'Register', end: false },
  { to: '/findings', label: 'Findings', end: false },
  { to: '/methodology', label: 'Methodology', end: false },
  { to: '/about', label: 'About', end: false },
] as const;

export function SiteHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <Link to="/" className={styles.brand}>
          <span className={styles.brandName}>{EDITORIAL_CONTENT.site.brand}</span>
          <span className={styles.brandDescriptor}>{EDITORIAL_CONTENT.site.descriptor}</span>
        </Link>

        <button
          type="button"
          className={styles.menuButton}
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          {menuOpen ? 'Close Menu' : 'Menu'}
        </button>

        <nav
          id="primary-navigation"
          aria-label="Primary navigation"
          className={`${styles.nav} ${menuOpen ? styles.navOpen : ''}`.trim()}
        >
          <ul className={styles.navList}>
            {NAV_ITEMS.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `${styles.navLink} ${isActive ? styles.active : ''}`.trim()
                  }
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
