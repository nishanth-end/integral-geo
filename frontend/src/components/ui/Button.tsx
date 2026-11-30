import type { ButtonHTMLAttributes, ReactNode } from 'react';
import styles from './Button.module.css';

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'default' | 'primary' | 'subtle';
  children: ReactNode;
}

export function Button({
  variant = 'default',
  className = '',
  type = 'button',
  children,
  ...rest
}: ButtonProps) {
  const variantClass =
    variant === 'primary' ? styles.primary : variant === 'subtle' ? styles.subtle : '';

  return (
    <button
      type={type}
      className={`${styles.button} ${variantClass} ${className}`.trim()}
      {...rest}
    >
      {children}
    </button>
  );
}
