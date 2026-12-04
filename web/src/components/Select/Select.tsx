import { type ReactNode, type SelectHTMLAttributes, forwardRef, useId } from 'react';

import { FieldChrome, type FieldSize, describedBy, fieldStyles as s } from '../Field/Field';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'size'> {
  label?: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  size?: FieldSize;
  optionalText?: string;
  /** Convenience: pass options instead of children. */
  options?: SelectOption[];
  /** Rendered as a disabled first option when no value is chosen. */
  placeholder?: string;
}

function Chevron() {
  return (
    <svg viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path
        d="M4 6l4 4 4-4"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/**
 * Dropdown built on the native <select>. This keeps keyboard navigation,
 * mobile pickers and screen-reader behaviour correct with zero JS.
 * A custom listbox (search, multi-select, rich options) can be added
 * later as a separate component without changing this API.
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  {
    id: idProp,
    label,
    hint,
    error,
    size = 'md',
    optionalText,
    options,
    placeholder,
    required,
    disabled,
    defaultValue,
    value,
    className,
    children,
    ...rest
  },
  ref,
) {
  const generated = useId();
  const id = idProp ?? `notx-select-${generated}`;
  const invalid = Boolean(error);

  const controlCls = [s.control, s.select, className].filter(Boolean).join(' ');

  const uncontrolledDefault =
    value === undefined && defaultValue === undefined && placeholder ? '' : defaultValue;

  return (
    <FieldChrome
      id={id}
      label={label}
      hint={hint}
      error={error}
      required={required}
      optionalText={optionalText}
    >
      <div
        className={controlCls}
        data-size={size}
        data-invalid={invalid || undefined}
        data-disabled={disabled || undefined}
      >
        <select
          ref={ref}
          id={id}
          className={s.native}
          required={required}
          disabled={disabled}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy(id, Boolean(error || hint))}
          value={value}
          defaultValue={uncontrolledDefault}
          {...rest}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options
            ? options.map((o) => (
                <option key={o.value} value={o.value} disabled={o.disabled}>
                  {o.label}
                </option>
              ))
            : children}
        </select>
        <span className={s.chevron}>
          <Chevron />
        </span>
      </div>
    </FieldChrome>
  );
});
