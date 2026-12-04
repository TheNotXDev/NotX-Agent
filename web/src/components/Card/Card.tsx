import { type HTMLAttributes, type ReactNode, type Ref, forwardRef } from 'react';

import styles from './Card.module.css';

export type CardVariant = 'default' | 'elevated' | 'outlined' | 'accent';
export type CardPadding = 'none' | 'sm' | 'md' | 'lg';

export interface CardProps extends HTMLAttributes<HTMLElement> {
  variant?: CardVariant;
  padding?: CardPadding;
  /** Hover lift + pointer cursor. Pair with onClick or wrap in a link. */
  interactive?: boolean;
  /** Draws a hairline between body and footer. */
  divided?: boolean;
  as?: 'div' | 'article' | 'section' | 'li';
}

const PAD: Record<CardPadding, string> = {
  none: styles.padNone,
  sm: styles.padSm,
  md: styles.padMd,
  lg: styles.padLg,
};

export const Card = forwardRef<HTMLElement, CardProps>(function Card(
  {
    variant = 'default',
    padding = 'md',
    interactive = false,
    divided = false,
    as: Tag = 'div',
    className,
    children,
    ...rest
  },
  ref,
) {
  const cls = [
    styles.card,
    variant !== 'default' && styles[variant],
    PAD[padding],
    interactive && styles.interactive,
    divided && styles.divided,
    className,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <Tag ref={ref as Ref<HTMLDivElement>} className={cls} {...rest}>
      {children}
    </Tag>
  );
});

/* ---- composable parts ---- */

export interface CardHeaderProps extends HTMLAttributes<HTMLDivElement> {
  title?: ReactNode;
  description?: ReactNode;
  /** Right-aligned slot, usually a Badge or icon button. */
  action?: ReactNode;
}

export function CardHeader({
  title,
  description,
  action,
  className,
  children,
  ...rest
}: CardHeaderProps) {
  const cls = [styles.header, className].filter(Boolean).join(' ');
  return (
    <div className={cls} {...rest}>
      <div>
        {title && <h3 className={styles.title}>{title}</h3>}
        {description && <p className={styles.description}>{description}</p>}
        {children}
      </div>
      {action}
    </div>
  );
}

export function CardBody({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  const cls = [styles.body, className].filter(Boolean).join(' ');
  return <div className={cls} {...rest} />;
}

export function CardFooter({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  const cls = [styles.footer, className].filter(Boolean).join(' ');
  return <div className={cls} {...rest} />;
}
