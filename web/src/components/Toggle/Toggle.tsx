import {
  type ButtonHTMLAttributes,
  type ReactNode,
  forwardRef,
  useCallback,
  useId,
  useState,
} from 'react';

import styles from './Toggle.module.css';

export interface ToggleProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'onChange' | 'type'> {
  /** Controlled state. */
  checked?: boolean;
  /** Initial state when uncontrolled. */
  defaultChecked?: boolean;
  onChange?: (checked: boolean) => void;
  label?: ReactNode;
  description?: ReactNode;
  labelPosition?: 'start' | 'end';
  size?: 'sm' | 'md';
}

/**
 * Accessible switch. Renders a real <button role="switch"> so it is
 * focusable, toggles on Space/Enter and announces its state.
 */
export const Toggle = forwardRef<HTMLButtonElement, ToggleProps>(function Toggle(
  {
    checked,
    defaultChecked = false,
    onChange,
    label,
    description,
    labelPosition = 'end',
    size = 'md',
    disabled,
    id: idProp,
    className,
    onClick,
    ...rest
  },
  ref,
) {
  const generated = useId();
  const id = idProp ?? `notx-toggle-${generated}`;
  const labelId = `${id}-label`;
  const descId = `${id}-desc`;

  const isControlled = checked !== undefined;
  const [internal, setInternal] = useState(defaultChecked);
  const value = isControlled ? checked : internal;

  const toggle = useCallback(() => {
    if (disabled) return;
    const next = !value;
    if (!isControlled) setInternal(next);
    onChange?.(next);
  }, [disabled, value, isControlled, onChange]);

  const rootCls = [styles.root, className].filter(Boolean).join(' ');

  return (
    <div
      className={rootCls}
      data-disabled={disabled || undefined}
      data-label-position={labelPosition}
    >
      <button
        ref={ref}
        id={id}
        type="button"
        role="switch"
        aria-checked={value}
        aria-labelledby={label ? labelId : undefined}
        aria-describedby={description ? descId : undefined}
        className={styles.switch}
        data-size={size}
        disabled={disabled}
        onClick={(e) => {
          onClick?.(e);
          if (!e.defaultPrevented) toggle();
        }}
        {...rest}
      >
        <span className={styles.thumb} aria-hidden="true" />
      </button>
      {(label || description) && (
        <span
          className={styles.text}
          onClick={toggle}
        >
          {label && (
            <span id={labelId} className={styles.label}>
              {label}
            </span>
          )}
          {description && (
            <span id={descId} className={styles.description}>
              {description}
            </span>
          )}
        </span>
      )}
    </div>
  );
});
