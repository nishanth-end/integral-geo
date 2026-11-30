import type { ReactNode } from 'react';
import { SiteFooter } from '../../components/navigation/SiteFooter';
import { SiteHeader } from '../../components/navigation/SiteHeader';
import styles from './AppLayout.module.css';

interface AppLayoutProps {
  children: ReactNode;
  width?: 'contained' | 'wide' | 'full';
  hideFooter?: boolean;
}

export function AppLayout({
  children,
  width = 'contained',
  hideFooter = false,
}: AppLayoutProps) {
  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <SiteHeader />
      <main id="main-content" className={`${styles.main} ${styles[width]}`.trim()} tabIndex={-1}>
        {children}
      </main>
      {!hideFooter && <SiteFooter />}
    </>
  );
}
