import type { CSSProperties } from 'react';

import styles from './showcase.module.css';

export interface SwatchDefinition {
  name: string;
  token: string;
  value: string;
}

export function Swatches({ colours }: { colours: SwatchDefinition[] }) {
  return (
    <div className={styles.swatchGrid}>
      {colours.map((colour) => (
        <div key={colour.token} className={styles.swatch}>
          <div
            className={styles.swatchColor}
            style={{ '--_swatch': `var(${colour.token})` } as CSSProperties}
          />
          <div className={styles.swatchMeta}>
            <span className={styles.swatchName}>{colour.name}</span>
            <span className={styles.swatchValue}>{colour.value}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
