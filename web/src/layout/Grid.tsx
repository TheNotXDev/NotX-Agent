import { type CSSProperties, type HTMLAttributes, forwardRef } from 'react';

import styles from './layout.module.css';

export interface GridProps extends HTMLAttributes<HTMLDivElement> {
  auto?: 'fill' | 'fit';
  minItemWidth?: string;
  gap?: string;
  columns?: string;
  as?: 'div' | 'ul' | 'ol' | 'section';
}

export const Grid = forwardRef<HTMLDivElement, GridProps>(
  function Grid(
    {
      auto = 'fit',
      minItemWidth = '220px',
      gap = 'var(--notx-space-4)',
      columns,
      as: Tag = 'div',
      className,
      style,
      children,
      ...rest
    },
    ref,
  ) {
    const cls = [styles.grid, className].filter(Boolean).join(' ');

    const inlineStyle: CSSProperties = {
      '--notx-grid-min': minItemWidth,
      gap,
      ...(columns ? { gridTemplateColumns: columns } : {}),
      ...style,
    } as CSSProperties;

    return (
      <Tag
        ref={ref as React.Ref<HTMLDivElement>}
        className={cls}
        style={inlineStyle}
        data-auto={columns ? undefined : auto}
        {...rest}
      >
        {children}
      </Tag>
    );
  },
);
