import { type CSSProperties, type HTMLAttributes, forwardRef } from 'react';

import styles from './layout.module.css';

export type ContainerWidth = 'sm' | 'md' | 'lg' | 'xl' | 'full';

export interface ContainerProps extends HTMLAttributes<HTMLDivElement> {
  width?: ContainerWidth;
  as?: 'div' | 'section' | 'article' | 'main' | 'header' | 'footer';
}

export const Container = forwardRef<HTMLDivElement, ContainerProps>(
  function Container(
    { width = 'xl', as: Tag = 'div', className, style, children, ...rest },
    ref,
  ) {
    const cls = [styles.container, className].filter(Boolean).join(' ');
    return (
      <Tag
        ref={ref as React.Ref<HTMLDivElement>}
        className={cls}
        style={style as CSSProperties}
        data-width={width}
        {...rest}
      >
        {children}
      </Tag>
    );
  },
);
