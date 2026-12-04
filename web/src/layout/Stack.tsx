import { type CSSProperties, type HTMLAttributes, type Ref, forwardRef } from 'react';

import styles from './layout.module.css';

export interface StackProps extends HTMLAttributes<HTMLElement> {
  direction?: 'row' | 'column';
  /** Any CSS length; pass a token, e.g. `var(--notx-space-6)`. */
  gap?: string;
  align?: 'start' | 'center' | 'end' | 'stretch' | 'baseline';
  justify?: 'start' | 'center' | 'end' | 'between' | 'around';
  wrap?: boolean;
  as?: 'div' | 'ul' | 'ol' | 'li' | 'nav' | 'span' | 'header' | 'footer';
}

/** Flex flow with token-driven gap. Column by default. */
export const Stack = forwardRef<HTMLElement, StackProps>(function Stack(
  {
    direction = 'column',
    gap = 'var(--notx-space-4)',
    align = 'stretch',
    justify = 'start',
    wrap = false,
    as: Tag = 'div',
    className,
    style,
    children,
    ...rest
  },
  ref,
) {
  const cls = [styles.stack, className].filter(Boolean).join(' ');
  const inlineStyle: CSSProperties = { gap, ...style };
  return (
    <Tag
      ref={ref as Ref<HTMLDivElement>}
      className={cls}
      style={inlineStyle}
      data-direction={direction}
      data-align={align}
      data-justify={justify}
      data-wrap={wrap ? 'wrap' : undefined}
      {...rest}
    >
      {children}
    </Tag>
  );
});
