import { type HTMLAttributes, forwardRef } from 'react';

import { Container, type ContainerWidth } from './Container';
import styles from './layout.module.css';

export interface SectionProps extends HTMLAttributes<HTMLElement> {
  label?: string;
  heading?: string;
  width?: ContainerWidth;
  as?: 'section' | 'div' | 'article';
}

export const Section = forwardRef<HTMLElement, SectionProps>(
  function Section(
    { label, heading, width = 'xl', as: Tag = 'section', children, className, ...rest },
    ref,
  ) {
    const cls = [styles.section, className].filter(Boolean).join(' ');
    return (
      <Tag ref={ref as React.Ref<HTMLElement>} className={cls} {...rest}>
        <Container width={width}>
          {label && (
            <p className={`notx-eyebrow ${styles['section__label']}`}>{label}</p>
          )}
          {heading && (
            <h2 className={styles['section__heading']}>{heading}</h2>
          )}
          <div className={styles['section__content']}>{children}</div>
        </Container>
      </Tag>
    );
  },
);
