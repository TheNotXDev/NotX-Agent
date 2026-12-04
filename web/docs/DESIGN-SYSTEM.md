# NotX Web Design System

**Task 01 • Foundation & Design System • Version 0.1**

> **You Set the Goal. I'll Find My Path.**

This specification is the visual and implementation baseline for NotX Web. It
covers foundation, responsive layout and reusable UI primitives only. It does
not prescribe the information architecture of onboarding, chat, settings or
integrations; those are separate tasks built on this system.

---

## 1. Design direction

### Intent

NotX should feel like a precise working instrument, not a game interface and not
a generic AI dashboard. The visual field is predominantly black and charcoal.
White carries information. Red is a signal with an explicit job.

### Five attributes

1. **Objective-led** — hierarchy makes the next meaningful action obvious.
2. **Controlled** — destructive, privileged and autonomous states are explicit.
3. **Technical** — mono metadata and exact geometry communicate machine state.
4. **Quiet** — the system avoids colour noise, oversized shadows and ornament.
5. **Forward** — geometric typography and the X imply direction and movement.

### Signature idea: the path X

The X is the only large brand symbol. It is drawn from two equal 45-degree
strokes crossing at the exact centre. In normal UI it is monochrome. In hero or
active contexts it may receive a restrained red glow. It should never be warped,
outlined with multiple colours, filled with photography, or used as a repeating
wallpaper.

### Visual rules

- Aim for **85% neutral, 10% white hierarchy, 5% red or functional colour** on a
  typical product view.
- Use one solid-red primary button per decision area, not one per card.
- Red communicates primary action, focus, active state, alert or the X. It is not
  a decorative section background.
- Depth comes from adjacent charcoal surfaces, one-pixel edges and a faint top
  highlight before it comes from shadows.
- Corners are precise but not sharp: 10px controls, 14px cards, 20px hero panels.
- Motion is functional and short. No ambient interface animation beyond the
  optional brand treatment, and all motion respects reduced-motion preference.

---

## 2. Colour system

### Primitive colours

#### Neutrals

| Token | Hex | Name | Use |
|---|---:|---|---|
| `--notx-neutral-0` | `#000000` | Void | Sunken surfaces, scrims |
| `--notx-neutral-50` | `#0A0A0C` | Base | Page background |
| `--notx-neutral-100` | `#101014` | Raised | Default card |
| `--notx-neutral-200` | `#16161C` | Overlay | Inputs, menus, elevated groups |
| `--notx-neutral-300` | `#1D1D24` | Layer 3 | Selected neutral surface |
| `--notx-neutral-400` | `#26262F` | Edge | Control track, strong separator |
| `--notx-neutral-500` | `#32323D` | Mid edge | Scrollbar, inactive control |
| `--notx-neutral-600` | `#4A4A57` | Quiet edge | Strong neutral border |
| `--notx-neutral-700` | `#6B6B7A` | Faint text | Nonessential metadata only |
| `--notx-neutral-800` | `#9A9AA6` | Muted text | Secondary body and labels |
| `--notx-neutral-900` | `#C9C9D2` | Secondary text | Important support copy |
| `--notx-neutral-950` | `#E8E8ED` | Primary text | Body and headings |
| `--notx-neutral-1000` | `#FFFFFF` | White | Maximum contrast, secondary button |

#### Signal red

| Token | Hex | Use |
|---|---:|---|
| `--notx-red-100` | `#FFE1E5` | Rare highlight on red-900 |
| `--notx-red-200` | `#FFB3BD` | High-contrast accent text |
| `--notx-red-300` | `#FF7D8D` | Accent text on dark surfaces |
| `--notx-red-400` | `#FF4D63` | Hover, focus, danger text |
| `--notx-red-500` | `#F5203C` | Primary brand signal and solid CTA |
| `--notx-red-600` | `#D90F2B` | Pressed CTA, accent border |
| `--notx-red-700` | `#A50A20` | Dark graphic accents |
| `--notx-red-800` | `#6B0615` | Deep red surface |
| `--notx-red-900` | `#33030A` | Deepest red surface |

#### Functional

| Token | Hex | Meaning |
|---|---:|---|
| `--notx-green-400` | `#3DDC97` | Success / connected / complete |
| `--notx-amber-400` | `#F5B544` | Warning / approval required |
| `--notx-blue-400` | `#4D9FFF` | Information / neutral progress |
| `--notx-red-400` | `#FF4D63` | Error / blocked / destructive |

### Semantic colour roles

Components consume semantic tokens such as `--notx-surface-raised`,
`--notx-text-muted`, `--notx-border-default` and `--notx-accent`, never raw
primitives. This permits a future alternate theme without component rewrites.

### Accessibility

Approximate contrast values using sRGB luminance:

| Pair | Approx. ratio | Result |
|---|---:|---|
| `#E8E8ED` on `#0A0A0C` | 16.4:1 | AAA body text |
| `#C9C9D2` on `#0A0A0C` | 12.0:1 | AAA body text |
| `#9A9AA6` on `#0A0A0C` | 7.0:1 | AAA body text |
| `#FF7D8D` on `#0A0A0C` | 7.6:1 | AAA body text |
| `#FFFFFF` on `#F5203C` | 4.2:1 | AA large / UI; primary label is 16px medium or larger |
| `#0A0A0C` on `#FFFFFF` | 19.8:1 | AAA body text |

`#F5203C` must not be used as small text on black. Accent text uses
`--notx-red-300`; the darker red is a fill, border or large graphic signal.

Do not communicate status by colour alone. Pair colour with a label, icon, dot,
shape or message.

---

## 3. Typography

### Families

| Role | Family | Weights | Fallback |
|---|---|---|---|
| Display / headings | Space Grotesk | 500, 600, 700 | Inter, system sans |
| Product UI / body | Inter | 400, 500, 600 | system sans |
| Machine state / code | JetBrains Mono | 400, 500 | system mono |

Google Fonts are requested in `index.html`, with system fallbacks so the product
remains usable if the request is blocked. A later production hardening pass
should self-host WOFF2 files to avoid a runtime third-party dependency.

### Scale

| Token | Size | Typical role |
|---|---:|---|
| `text-2xs` | 11px | Dense metadata, badge text |
| `text-xs` | 12px | Captions, hints, eyebrow labels |
| `text-sm` | 14px | Controls, secondary body |
| `text-md` | 16px | Default body, large control |
| `text-lg` | 18px | Card title, lead UI text |
| `text-xl` | 22px | H3, compact page heading |
| `text-2xl` | 28px | H2 |
| `text-3xl` | 36px | Mobile H1 |
| `text-4xl` | 48px | Desktop H1 |
| `text-5xl` | 64px | Marketing display only |

Rules:

- Body copy uses line height 1.5 to 1.65 and a readable measure around 65–75
  characters.
- Display type may use `-0.03em`; body text remains at normal tracking.
- All-caps is reserved for 11–12px mono eyebrows with `0.16em` tracking.
- Never place a full paragraph in monospaced type.

---

## 4. Spacing, shape and elevation

### Spacing

A 4px base unit creates the scale:

`0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128px`

Use 12px for close control relationships, 16–24px inside components, 32–48px
between component groups, and 64–96px between major page sections.

### Radius

| Token | Value | Use |
|---|---:|---|
| `radius-xs` | 4px | Code, small focus shapes |
| `radius-sm` | 6px | Compact controls |
| `radius-md` | 10px | Buttons and form controls |
| `radius-lg` | 14px | Cards |
| `radius-xl` | 20px | Hero or large panel |
| `radius-2xl` | 28px | Rare display container |
| `radius-full` | 9999px | Toggle, dot, badge |

### Elevation

Dark UI should rely on edge contrast first. Use `shadow-xs` for a thumb,
`shadow-md` for floating cards and dropdowns, and `shadow-lg` only for temporary
overlays. `shadow-accent` is restricted to the current priority item and primary
button hover.

---

## 5. Responsive layout foundation

### Containers and gutters

| Range | Gutter | Section rhythm |
|---|---:|---:|
| 360–767px | 20px | 64px |
| 768–1199px | 32px | 80px |
| 1200px+ | 40px | 96px |

Container widths are 640, 768, 1024 and 1200px. `Container` defaults to 1200px
and is centred with fluid side gutters.

### Layout primitives

- `Container`: bounded page width and responsive gutter.
- `Stack`: row/column flex flow with token gap and alignment props.
- `Grid`: auto-fit or auto-fill tracks based on a minimum item width.
- `Section`: major vertical rhythm, section label and heading.

Prefer content-driven grids such as `minmax(min(300px, 100%), 1fr)` over many
page-specific media queries. Use explicit breakpoints only when the content
relationship genuinely changes, such as a hero switching from one to two
columns.

### Minimum viewport

The foundation supports 360px and up. Controls may wrap but must not cause
horizontal page scroll. Target sizes default to 40px, with 48px large controls.

---

## 6. Components

### Button

Variants:

- **Primary:** solid signal red, white text. One dominant action per decision area.
- **Secondary:** white fill, black text. High prominence without semantic red.
- **Outline:** transparent, strong edge. Default secondary action.
- **Ghost:** no resting chrome. Toolbars and low-priority actions.
- **Danger:** red text and edge, transparent fill. Destructive only.

Sizes are 36, 40 and 48px. All support icons, loading, disabled, block and
icon-only states. Icon-only buttons require an `aria-label`.

### Input and Textarea

A field includes an associated label, optional marker, required state, hint,
error, leading/trailing adornment, disabled state and three sizes. The focus ring
is red and visible in addition to the focus border. Error text uses `role=alert`.
Textarea uses the same chrome and permits vertical resizing.

### Select

The foundation dropdown is a styled native `<select>`. This is intentional: it
preserves keyboard behaviour, mobile pickers, form submission and screen-reader
semantics with no JavaScript. Searchable, multi-select and rich-option listboxes
should be introduced later as separate components rather than making the basic
select fragile.

### Toggle

A button with `role=switch`, `aria-checked`, label and description. It supports
controlled and uncontrolled state, small/default size, label side and disabled
state. Space and Enter work because it remains a native button.

### Card

Variants are default, elevated, outlined and accent. Padding is none, small,
medium or large. Cards are composable through `CardHeader`, `CardBody` and
`CardFooter`. The `interactive` visual state must be paired with a real link or
click action in product views.

### Badge

Neutral, accent, success, warning, danger, info and outline tones. The optional
dot reinforces state but does not replace the text label.

### XMark

Scalable SVG with named sizes from 16 to 160px and numeric override. `glow` is
for hero or active brand contexts only. It renders with `aria-hidden`; the
surrounding brand link or heading provides the accessible name.

---

## 7. Interaction and motion

Durations:

- 80ms: instant feedback
- 140ms: hover and colour transition
- 220ms: state change and control movement
- 380ms: large enter/exit transition

Use the standard easing for colour and state, ease-out for movement. Translate
interactive cards by no more than 2px. Buttons may move down 1px on press.

The global reduced-motion media query reduces animations and transitions to
near-zero. Any later JavaScript animation must also check `prefers-reduced-motion`.

---

## 8. Accessibility baseline

- Semantic native elements are the default.
- Keyboard focus uses a 2px `#FF4D63` ring with 2px offset.
- No component removes focus without replacing it.
- Labels are programmatically associated with form controls.
- Error, loading, disabled and checked states are exposed to assistive technology.
- Colour is never the only state signifier.
- Normal body and muted text meet WCAG AA, generally AAA, on the base surface.
- Reduced motion is respected globally.
- The page remains functional when remote fonts fail.

This is a baseline, not a completed accessibility certification. Every future
screen needs keyboard, zoom, screen-reader and contrast testing with its final
content.

---

## 9. Extension rules

1. Add a semantic token before hardcoding a value in a component.
2. Extend an existing component variant only when the behaviour and anatomy are
   the same. Create a new component when semantics differ.
3. Keep runtime dependencies out unless they remove significant, repeated
   complexity. A UI framework is not needed for this system.
4. Export every public primitive through `components/index.ts` or
   `layout/index.ts`.
5. Keep feature code out of components. Components receive state and callbacks;
   feature modules own data fetching, permissions and business logic.
6. Maintain dark-only behaviour for now. A light theme can be added by defining
   the semantic token layer under a second theme selector.
7. Add automated tests before using these primitives in critical workflows.

---

## 10. Task 01 boundaries and open work

Implemented now:

- Vite + React + TypeScript frontend foundation.
- Primitive and semantic CSS custom properties.
- Reset, base styles, focus and reduced-motion handling.
- Responsive container, stack, grid and section primitives.
- Button, Input, Textarea, Select, Toggle, Card, Badge and XMark components.
- Interactive design-system showcase.

Intentionally not implemented:

- Onboarding, chat, settings, integrations or their navigation.
- Router, app shell or route-level loading boundaries.
- API client, authentication, agent state or Python gateway wiring.
- Toast, modal, tooltip, tabs, table, command palette or custom listbox.
- Production font hosting.
- Unit, interaction, accessibility, visual regression or end-to-end tests.
- Light theme.

These are later tasks. Task 02 should start by agreeing on the first product
flow and app-shell information architecture, then consume these primitives
rather than changing their visual contract ad hoc.
