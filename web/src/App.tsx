import { useState } from 'react';

import {
  Badge,
  Button,
  Card,
  CardBody,
  CardFooter,
  CardHeader,
  Input,
  Select,
  Textarea,
  Toggle,
  XMark,
} from './components';
import { Container } from './layout/Container';
import { Grid } from './layout/Grid';
import { Section } from './layout/Section';
import { Swatches, type SwatchDefinition } from './showcase/Swatches';
import styles from './showcase/showcase.module.css';

const NEUTRALS: SwatchDefinition[] = [
  { name: 'Void', token: '--notx-neutral-0', value: '#000000' },
  { name: 'Base', token: '--notx-neutral-50', value: '#0A0A0C' },
  { name: 'Raised', token: '--notx-neutral-100', value: '#101014' },
  { name: 'Overlay', token: '--notx-neutral-200', value: '#16161C' },
  { name: 'Edge', token: '--notx-neutral-400', value: '#26262F' },
  { name: 'Muted', token: '--notx-neutral-800', value: '#9A9AA6' },
  { name: 'Primary', token: '--notx-neutral-950', value: '#E8E8ED' },
  { name: 'White', token: '--notx-neutral-1000', value: '#FFFFFF' },
];

const SIGNAL: SwatchDefinition[] = [
  { name: 'Red 300', token: '--notx-red-300', value: '#FF7D8D' },
  { name: 'Red 400', token: '--notx-red-400', value: '#FF4D63' },
  { name: 'Signal', token: '--notx-red-500', value: '#F5203C' },
  { name: 'Red 600', token: '--notx-red-600', value: '#D90F2B' },
  { name: 'Success', token: '--notx-green-400', value: '#3DDC97' },
  { name: 'Warning', token: '--notx-amber-400', value: '#F5B544' },
  { name: 'Info', token: '--notx-blue-400', value: '#4D9FFF' },
];

const Arrow = () => (
  <svg viewBox="0 0 18 18" fill="none" aria-hidden="true">
    <path d="M3.5 9h11M10.5 5l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const Search = () => (
  <svg viewBox="0 0 18 18" fill="none" aria-hidden="true">
    <circle cx="8" cy="8" r="4.5" stroke="currentColor" strokeWidth="1.5" />
    <path d="m11.5 11.5 3 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
  </svg>
);

const SPACES = [4, 8, 12, 16, 24, 32, 48, 64, 96];

function App() {
  const [precisionMode, setPrecisionMode] = useState(true);

  return (
    <div className={styles.app}>
      <header className={styles.nav}>
        <Container className={styles.navInner}>
          <a className={styles.brand} href="#top" aria-label="NotX design system home">
            <span className={styles.brandMark}>
              <XMark size="xs" />
            </span>
            <span>NotX Web</span>
          </a>
          <div className={styles.navMeta}>
            <span>Foundation & Design System</span>
            <Badge tone="accent" dot>Task 01</Badge>
          </div>
        </Container>
      </header>

      <main id="top">
        <section className={styles.hero}>
          <Container>
            <div className={styles.heroGrid}>
              <div className={styles.heroCopy}>
                <div className={styles.kicker}>
                  <span className={styles.kickerLine} />
                  <span className="notx-eyebrow">NotX / System 01</span>
                </div>
                <h1 className={styles.heroTitle}>
                  Direction over <span className={styles.heroTitleAccent}>destination.</span>
                </h1>
                <p className={styles.tagline}>“You Set the Goal. I'll Find My Path.”</p>
                <p className={styles.heroDescription}>
                  A dark, precise interface system for an objective-driven agent. Charcoal surfaces,
                  high-contrast typography and a single controlled signal red keep attention on intent,
                  state and action.
                </p>
                <div className={styles.heroActions}>
                  <Button variant="primary" size="lg" trailingIcon={<Arrow />}>
                    Primary action
                  </Button>
                  <Button variant="outline" size="lg">Secondary action</Button>
                </div>
                <div className={styles.heroStats} aria-label="Foundation summary">
                  <div className={styles.stat}>
                    <span className={styles.statValue}>13</span>
                    <span className={styles.statLabel}>token groups</span>
                  </div>
                  <div className={styles.stat}>
                    <span className={styles.statValue}>8</span>
                    <span className={styles.statLabel}>UI primitives</span>
                  </div>
                  <div className={styles.stat}>
                    <span className={styles.statValue}>0</span>
                    <span className={styles.statLabel}>UI libraries</span>
                  </div>
                </div>
              </div>
              <div className={styles.markStage} aria-hidden="true">
                <span className={styles.orbit} />
                <XMark className={styles.mark} size="hero" glow />
              </div>
            </div>
          </Container>
        </section>

        <Section
          id="colour"
          className={styles.sectionRule}
          label="01 / Colour"
          heading="A restrained palette with one signal."
        >
          <p className={styles.intro}>
            Near-black is the canvas, charcoal creates depth and white carries information. Red is not
            decoration: it identifies primary action, focus, active state and the X. Functional colours
            appear only when their meaning is required.
          </p>
          <div style={{ marginTop: 'var(--notx-space-8)' }}>
            <p className="notx-eyebrow" style={{ marginBottom: 'var(--notx-space-4)' }}>Neutral ramp</p>
            <Swatches colours={NEUTRALS} />
          </div>
          <div style={{ marginTop: 'var(--notx-space-8)' }}>
            <p className="notx-eyebrow" style={{ marginBottom: 'var(--notx-space-4)' }}>Signal & status</p>
            <Swatches colours={SIGNAL} />
          </div>
        </Section>

        <Section
          id="type"
          className={styles.sectionRule}
          label="02 / Typography"
          heading="Technical without feeling mechanical."
        >
          <p className={styles.intro}>
            Space Grotesk gives display copy a geometric, forward posture. Inter keeps dense product UI
            neutral and readable. JetBrains Mono distinguishes paths, IDs, states and machine output.
          </p>
          <div className={styles.typeList} style={{ marginTop: 'var(--notx-space-8)' }}>
            <div className={styles.typeRow}>
              <span className={styles.typeToken}>64 / 1.1</span>
              <span className={styles.displaySample}>Find the path.</span>
            </div>
            <div className={styles.typeRow}>
              <span className={styles.typeToken}>28 / 1.25</span>
              <span className={styles.headingSample}>Objective-aware by design.</span>
            </div>
            <div className={styles.typeRow}>
              <span className={styles.typeToken}>16 / 1.65</span>
              <span className={styles.bodySample}>
                Every interface choice should reduce uncertainty, preserve operator control and make
                the current state legible before the next action is taken.
              </span>
            </div>
            <div className={styles.typeRow}>
              <span className={styles.typeToken}>14 / mono</span>
              <span className={styles.monoSample}>path://objectives/current • state: ready</span>
            </div>
          </div>
        </Section>

        <Section
          id="controls"
          className={styles.sectionRule}
          label="03 / Controls"
          heading="Clear hierarchy, complete states."
        >
          <Grid minItemWidth="300px" gap="var(--notx-space-6)">
            <div className={styles.panel}>
              <h3 className={styles.panelTitle}>Button hierarchy</h3>
              <div className={styles.demoRow}>
                <Button variant="primary">Primary</Button>
                <Button variant="secondary">Secondary</Button>
                <Button variant="outline">Outline</Button>
              </div>
              <div className={styles.demoRow}>
                <Button variant="ghost">Ghost</Button>
                <Button variant="danger">Danger</Button>
                <Button variant="outline" disabled>Disabled</Button>
                <Button variant="primary" loading>Working</Button>
              </div>
              <div className={styles.demoRow}>
                <Button variant="outline" size="sm">Small</Button>
                <Button variant="outline" size="md">Medium</Button>
                <Button variant="outline" size="lg">Large</Button>
                <Button variant="ghost" iconOnly aria-label="Search" leadingIcon={<Search />} />
              </div>
            </div>

            <div className={styles.panel}>
              <h3 className={styles.panelTitle}>Badges & states</h3>
              <div className={styles.demoRow}>
                <Badge tone="neutral">Neutral</Badge>
                <Badge tone="accent" dot>Active</Badge>
                <Badge tone="success" dot>Online</Badge>
                <Badge tone="warning" dot>Review</Badge>
                <Badge tone="danger" dot>Blocked</Badge>
                <Badge tone="info">Info</Badge>
                <Badge tone="outline">V0.1</Badge>
              </div>
              <div className={styles.toggleList} style={{ marginTop: 'var(--notx-space-8)' }}>
                <Toggle
                  checked={precisionMode}
                  onChange={setPrecisionMode}
                  label="Precision mode"
                  description={precisionMode ? 'Enabled — constrained path selection.' : 'Disabled'}
                />
                <Toggle
                  label="Background activity"
                  description="Example uncontrolled toggle."
                  defaultChecked={false}
                />
                <Toggle label="Unavailable option" disabled />
              </div>
            </div>
          </Grid>
        </Section>

        <Section
          id="forms"
          className={styles.sectionRule}
          label="04 / Forms"
          heading="Native behaviour, consistent chrome."
        >
          <div className={styles.panel}>
            <div className={styles.formGrid}>
              <Input
                label="Objective name"
                placeholder="Define a clear outcome"
                hint="Use a concise, measurable result."
                required
              />
              <Input
                label="Search paths"
                placeholder="Filter by name or state"
                leadingIcon={<Search />}
                optionalText="Optional"
              />
              <Select
                label="Execution profile"
                placeholder="Choose a profile"
                options={[
                  { value: 'standard', label: 'Standard' },
                  { value: 'custom', label: 'Custom' },
                  { value: 'full', label: 'Full system' },
                ]}
                hint="Permissions remain subject to the host operating system."
              />
              <Input
                label="Invalid example"
                defaultValue="Unbounded objective"
                error="Add a completion condition before continuing."
              />
              <div className={styles.spanTwo}>
                <Textarea
                  label="Completion condition"
                  placeholder="Describe what must be true for this objective to be complete…"
                  optionalText="Optional"
                  hint="Plain text, maximum 2,000 characters."
                  maxLength={2000}
                />
              </div>
            </div>
          </div>
        </Section>

        <Section
          id="cards"
          className={styles.sectionRule}
          label="05 / Cards"
          heading="Containers that organise, not decorate."
        >
          <Grid minItemWidth="260px" gap="var(--notx-space-5)">
            <Card variant="default">
              <CardHeader title="Default surface" description="Quiet structure for most content." action={<Badge>Base</Badge>} />
              <CardBody>
                <p className={styles.cardBodyText}>A one-pixel border and top highlight separate the card from the canvas without a heavy shadow.</p>
              </CardBody>
            </Card>

            <Card variant="elevated" interactive>
              <CardHeader title="Interactive surface" description="Lift and stronger elevation on hover." action={<Badge tone="info">Hover</Badge>} />
              <CardBody>
                <p className={styles.cardBodyText}>Use for navigable summaries. The whole card must be wrapped in a link or receive an explicit click action.</p>
              </CardBody>
            </Card>

            <Card variant="accent" divided>
              <CardHeader title="Signal surface" description="Reserved for priority or current state." action={<Badge tone="accent" dot>Active</Badge>} />
              <CardBody>
                <p className={styles.cardBodyText}>A restrained red edge replaces loud fills, preserving the product's mostly monochrome visual field.</p>
              </CardBody>
              <CardFooter>
                <Button size="sm" variant="ghost">Dismiss</Button>
                <Button size="sm" variant="primary">Inspect</Button>
              </CardFooter>
            </Card>
          </Grid>
        </Section>

        <Section
          id="spacing"
          className={styles.sectionRule}
          label="06 / Spacing & Layout"
          heading="A four-pixel rhythm that scales cleanly."
        >
          <Grid minItemWidth="300px" gap="var(--notx-space-8)">
            <div className={styles.panel}>
              <h3 className={styles.panelTitle}>Spacing scale</h3>
              <div className={styles.spaceList}>
                {SPACES.map((px) => (
                  <div key={px} className={styles.spaceRow}>
                    <span>space-{px / 4}</span>
                    <span
                      className={styles.spaceBar}
                      style={{ '--_space': `${px}px` } as React.CSSProperties}
                    />
                    <span>{px}px</span>
                  </div>
                ))}
              </div>
            </div>
            <Card variant="outlined" padding="lg">
              <CardHeader title="Responsive foundation" description="Mobile-first with fluid grids and bounded content." />
              <CardBody>
                <p className={styles.cardBodyText}>
                  Page gutters are 20px on mobile, 32px on tablet and 40px on desktop. The primary content container stops at 1200px. Grids use auto-fit and minimum item widths, so components wrap from one to many columns without page-specific breakpoints.
                </p>
                <div className={styles.demoRow} style={{ marginTop: 'var(--notx-space-6)' }}>
                  <Badge tone="outline">360+</Badge>
                  <Badge tone="outline">768+</Badge>
                  <Badge tone="outline">1200+</Badge>
                  <Badge tone="success" dot>Reduced motion</Badge>
                </div>
              </CardBody>
            </Card>
          </Grid>
        </Section>
      </main>

      <footer className={styles.footer}>
        <Container className={styles.footerInner}>
          <span>NotX Web • Task 01 • Foundation only</span>
          <span>You Set the Goal. I'll Find My Path.</span>
        </Container>
      </footer>
    </div>
  );
}

export default App;
