import { type CSSProperties, type HTMLAttributes, forwardRef } from 'react';

import styles from './layout.module.css';

export interface StackProps extends HTMLAttributes<HTMLDivElement> {
  direction?: 'row' | 'column';
  gap?: string;
  align?: 'start' | 'center' | 'end' | 'stretch' | 'baseline';
  justify?: 'start' | 'center' | 'end' | 'between' | 'around';
  wrap?: boolean;
  as?: 'div' | 'ul' | 'ol' | 'li' | 'nav' | 'span' | 'header' | 'footer';
}

export const Stack = forwardRef<HTMLDivElement, StackProps>(
  function Stack(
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
        ref={ref as React.Ref<HTMLDivElement>}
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
  },
);
