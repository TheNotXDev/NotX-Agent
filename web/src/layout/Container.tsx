import { type HTMLAttributes, type Ref, forwardRef } from 'react';

import styles from './layout.module.css';

export type ContainerWidth = 'sm' | 'md' | 'lg' | 'xl' | 'full';

export interface ContainerProps extends HTMLAttributes<HTMLElement> {
  width?: ContainerWidth;
  as?: 'div' | 'section' | 'article' | 'main' | 'header' | 'footer';
}

/** Max-width page container with responsive gutters. */
export const Container = forwardRef<HTMLElement, ContainerProps>(function Container(
  { width = 'xl', as: Tag = 'div', className, children, ...rest },
  ref,
) {
  const cls = [styles.container, className].filter(Boolean).join(' ');
  return (
    <Tag ref={ref as Ref<HTMLDivElement>} className={cls} data-width={width} {...rest}>
      {children}
    </Tag>
  );
});
