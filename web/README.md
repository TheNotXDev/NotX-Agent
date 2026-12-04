# NotX Web

Frontend for NotX Agent.

> **You Set the Goal. I'll Find My Path.**

This directory contains **Task 01: Foundation & Design System** only. Onboarding,
chat, settings and integrations are separate tasks and are intentionally absent.

---

## Status

| Area | State |
|---|---|
| Design tokens | Implemented |
| Global styles / reset | Implemented |
| Layout primitives | Implemented |
| Core UI components | Implemented (Button, Input, Textarea, Card, Toggle, Select, Badge, XMark) |
| Showcase route | Implemented (`/`) |
| Onboarding, chat, settings, integrations | Not started (later tasks) |
| Routing, data layer, API client | Not started (later tasks) |
| Automated tests | Not started |

---

## Requirements

- Node.js 20.19 or newer (Node 22 LTS recommended)
- npm 10 or newer

## Install and run

```bash
cd web
npm install
npm run dev
```

The dev server prints a local URL. Open it to see the design system showcase.

```bash
npm run build      # type-check + production build to dist/
npm run preview    # serve the production build locally
npm run typecheck  # type-check only
```

## Dependencies

Runtime dependencies are deliberately limited to `react` and `react-dom`.
There is no UI kit, no CSS framework, no icon package, no animation library and
no state-management library. Styling is plain CSS with custom properties and CSS
Modules, both native to Vite.

If a later task needs routing or data fetching, add it then; do not add it
speculatively here.

## Structure

```text
web/
├── index.html
├── package.json
├── tsconfig.json
├── tsconfig.node.json
├── vite.config.ts
├── docs/
│   └── DESIGN-SYSTEM.md        # the written spec: palette, type, spacing, rules
└── src/
    ├── main.tsx                # app entry
    ├── App.tsx                 # Task 01 showcase page
    ├── vite-env.d.ts
    ├── styles/
    │   ├── tokens.css          # single source of truth for all design values
    │   ├── reset.css           # modern, minimal reset
    │   ├── base.css            # element defaults, focus ring, scrollbars, utilities
    │   └── index.css           # the only file the app imports
    ├── layout/
    │   ├── Container.tsx       # max-width page gutter
    │   ├── Stack.tsx           # vertical/horizontal flow with token gap
    │   ├── Grid.tsx            # responsive auto-fit grid
    │   ├── Section.tsx         # vertical rhythm block with heading
    │   └── layout.module.css
    ├── components/
    │   ├── Button/
    │   ├── Input/
    │   ├── Textarea/
    │   ├── Card/
    │   ├── Toggle/
    │   ├── Select/
    │   ├── Badge/
    │   ├── XMark/              # the brand X symbol, as SVG
    │   └── index.ts            # barrel export
    └── showcase/
        ├── Swatches.tsx        # token documentation blocks used by App
        └── showcase.module.css
```

## Conventions

**Tokens first.** No component file contains a raw hex colour, pixel size or
duration. Every value is `var(--notx-*)` from `styles/tokens.css`. To restyle the
product, edit tokens, not components.

**One component, one folder.** `components/Button/Button.tsx` +
`components/Button/Button.module.css` + `index.ts`. Export through
`components/index.ts` so imports stay `import { Button } from '../components'`.

**Props over variants-in-CSS.** Each component exposes a small, typed `variant`
and `size` union. Adding a variant means adding one union member and one CSS
class, nothing else.

**Native elements.** Button renders `<button>`, Input renders `<input>`, Toggle
renders a real `<button role="switch">`, Select renders a native `<select>`.
Keyboard behaviour, form submission and screen-reader semantics come free and
stay correct. All components forward refs and spread the rest of their native
props.

**Dark is the only theme.** Tokens are declared on `:root` under
`[data-theme='dark']` so a light theme can be added later by adding a second
block, without touching any component.

## Accessibility baseline

- Body text on the base surface is `#E8E8ED` on `#0A0A0C` (about 16.8:1).
- Muted text `#9A9AA6` on base is about 7.1:1, above WCAG AA for body text.
- Red is used for accent, state and emphasis; red text is only used at
  `--notx-red-300` or lighter on dark surfaces, never `--notx-red-600` on black.
- Every interactive element has a visible `:focus-visible` ring
  (2px `--notx-focus` + 2px offset), never removed.
- Hit targets are at least 36px tall; default size is 40px, large is 48px.
- Motion respects `prefers-reduced-motion: reduce`.

## License

The repository has no license file. Until one is added, do not assume reuse is
permitted. All code here is original to this project; no branding, assets or
source were copied from other projects.
