import type { ReactNode } from 'react';

import styles from './field.module.css';

export type FieldSize = 'sm' | 'md' | 'lg';

export interface FieldChromeProps {
  id: string;
  label?: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  required?: boolean;
  optionalText?: string;
  children: ReactNode;
}

/**
 * Shared label / hint / error wrapper. Not exported from the barrel;
 * it is an internal building block for Input, Textarea and Select.
 */
export function FieldChrome({
  id,
  label,
  hint,
  error,
  required,
  optionalText,
  children,
}: FieldChromeProps) {
  const messageId = `${id}-message`;
  return (
    <div className={styles.field}>
      {label && (
        <label htmlFor={id} className={styles.label}>
          <span>
            {label}
            {required && (
              <span className={styles.required} aria-hidden="true">
                *
              </span>
            )}
          </span>
          {!required && optionalText && (
            <span className={styles.optional}>{optionalText}</span>
          )}
        </label>
      )}
      {children}
      {(error || hint) && (
        <p
          id={messageId}
          className={styles.message}
          data-tone={error ? 'error' : 'hint'}
          role={error ? 'alert' : undefined}
        >
          {error || hint}
        </p>
      )}
    </div>
  );
}

export function describedBy(id: string, hasMessage: boolean): string | undefined {
  return hasMessage ? `${id}-message` : undefined;
}

export { styles as fieldStyles };
