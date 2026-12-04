import { type InputHTMLAttributes, type ReactNode, forwardRef, useId } from 'react';

import { FieldChrome, type FieldSize, describedBy, fieldStyles as s } from '../Field/Field';

export interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label?: ReactNode;
  hint?: ReactNode;
  /** When set, the field is marked invalid and the message replaces the hint. */
  error?: ReactNode;
  size?: FieldSize;
  leadingIcon?: ReactNode;
  trailingIcon?: ReactNode;
  optionalText?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  {
    id: idProp,
    label,
    hint,
    error,
    size = 'md',
    leadingIcon,
    trailingIcon,
    optionalText,
    required,
    disabled,
    className,
    ...rest
  },
  ref,
) {
  const generated = useId();
  const id = idProp ?? `notx-input-${generated}`;
  const invalid = Boolean(error);

  const controlCls = [s.control, trailingIcon && s.hasEnd, className]
    .filter(Boolean)
    .join(' ');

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
        {leadingIcon && (
          <span className={`${s.adornment} ${s.adornmentStart}`}>{leadingIcon}</span>
        )}
        <input
          ref={ref}
          id={id}
          className={s.native}
          required={required}
          disabled={disabled}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy(id, Boolean(error || hint))}
          {...rest}
        />
        {trailingIcon && (
          <span className={`${s.adornment} ${s.adornmentEnd}`}>{trailingIcon}</span>
        )}
      </div>
    </FieldChrome>
  );
});
