import type { SVGAttributes } from 'react';

export type XMarkSize = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'hero';

const SIZES: Record<XMarkSize, number> = {
  xs: 16,
  sm: 24,
  md: 36,
  lg: 56,
  xl: 80,
  hero: 160,
};

export interface XMarkProps extends SVGAttributes<SVGSVGElement> {
  size?: XMarkSize | number;
  /** Stroke colour. Defaults to currentColor. */
  color?: string;
  /** Make the two strokes glow red via filter. */
  glow?: boolean;
}

/**
 * The NotX brand symbol – a pure, geometric X rendered as SVG.
 *
 * - Clean geometry: two strokes crossing at the exact centre at 45deg.
 * - `glow` applies the accent colour halo used in hero contexts.
 * - Scales freely as SVG; no bitmap artefacts at any size.
 */
export function XMark({
  size = 'md',
  color = 'currentColor',
  glow = false,
  style,
  ...rest
}: XMarkProps) {
  const px = typeof size === 'number' ? size : SIZES[size];
  const strokeWidth = Math.max(1.5, px * 0.075);
  const id = `notx-xglow-${px}`;

  return (
    <svg
      viewBox="0 0 100 100"
      width={px}
      height={px}
      fill="none"
      aria-hidden="true"
      style={style}
      {...rest}
    >
      {glow && (
        <defs>
          <filter id={id} x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="blur" />
            <feColorMatrix
              in="blur"
              type="matrix"
              values="1 0 0 0 0.96   0 0.07 0 0 0.11   0 0 0 0 0.14  0 0 0 0.9 0"
              result="redGlow"
            />
            <feMerge>
              <feMergeNode in="redGlow" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
      )}
      <g filter={glow ? `url(#${id})` : undefined}>
        <line
          x1="12" y1="12" x2="88" y2="88"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        <line
          x1="88" y1="12" x2="12" y2="88"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
      </g>
    </svg>
  );
}
