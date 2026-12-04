import { type ReactNode, type TextareaHTMLAttributes, forwardRef, useId } from 'react';

import { FieldChrome, type FieldSize, describedBy, fieldStyles as s } from '../Field/Field';

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  size?: FieldSize;
  optionalText?: string;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(function Textarea(
  {
    id: idProp,
    label,
    hint,
    error,
    size = 'md',
    optionalText,
    required,
    disabled,
    rows = 4,
    className,
    ...rest
  },
  ref,
) {
  const generated = useId();
  const id = idProp ?? `notx-textarea-${generated}`;
  const invalid = Boolean(error);

  const controlCls = [s.control, s.textarea, className].filter(Boolean).join(' ');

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
        <textarea
          ref={ref}
          id={id}
          className={s.native}
          rows={rows}
          required={required}
          disabled={disabled}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy(id, Boolean(error || hint))}
          {...rest}
        />
      </div>
    </FieldChrome>
  );
});
