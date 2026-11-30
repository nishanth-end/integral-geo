import styles from './Divider.module.css';

interface DividerProps {
  variant?: 'single' | 'double' | 'subtle';
  className?: string;
}

export function Divider({ variant = 'single', className = '' }: DividerProps) {
  const variantClass =
    variant === 'double' ? styles.double : variant === 'subtle' ? styles.subtle : '';
  return <hr className={`${styles.divider} ${variantClass} ${className}`.trim()} />;
}
