import { type HTMLAttributes, type Ref, forwardRef } from 'react';

import { Container, type ContainerWidth } from './Container';
import styles from './layout.module.css';

export interface SectionProps extends HTMLAttributes<HTMLElement> {
  /** Small mono eyebrow above the heading, e.g. "01 / Colour". */
  label?: string;
  heading?: string;
  width?: ContainerWidth;
  as?: 'section' | 'div' | 'article';
}

/** Vertical rhythm block: eyebrow + heading + content inside a Container. */
export const Section = forwardRef<HTMLElement, SectionProps>(function Section(
  { label, heading, width = 'xl', as: Tag = 'section', children, className, ...rest },
  ref,
) {
  const cls = [styles.section, className].filter(Boolean).join(' ');
  return (
    <Tag ref={ref as Ref<HTMLDivElement>} className={cls} {...rest}>
      <Container width={width}>
        {label && <p className={`notx-eyebrow ${styles.sectionLabel}`}>{label}</p>}
        {heading && <h2 className={styles.sectionHeading}>{heading}</h2>}
        <div className={styles.sectionContent}>{children}</div>
      </Container>
    </Tag>
  );
});
