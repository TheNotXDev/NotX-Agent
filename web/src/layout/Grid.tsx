import { type CSSProperties, type HTMLAttributes, type Ref, forwardRef } from 'react';

import styles from './layout.module.css';

export interface GridProps extends HTMLAttributes<HTMLElement> {
  /** auto-fit collapses empty tracks; auto-fill keeps them. */
  auto?: 'fill' | 'fit';
  /** Minimum track width before wrapping. */
  minItemWidth?: string;
  gap?: string;
  /** Explicit `grid-template-columns`; overrides the auto behaviour. */
  columns?: string;
  as?: 'div' | 'ul' | 'ol' | 'section';
}

/** Responsive grid that wraps by item width, not by page breakpoint. */
export const Grid = forwardRef<HTMLElement, GridProps>(function Grid(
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

  const inlineStyle = {
    '--notx-grid-min': minItemWidth,
    gap,
    ...(columns ? { gridTemplateColumns: columns } : {}),
    ...style,
  } as CSSProperties;

  return (
    <Tag
      ref={ref as Ref<HTMLDivElement>}
      className={cls}
      style={inlineStyle}
      data-auto={columns ? undefined : auto}
      {...rest}
    >
      {children}
    </Tag>
  );
});
