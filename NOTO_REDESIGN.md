# Noto — UI Redesign Spec ("Cool Light")

> **For Claude Code:** Change the Noto frontend (`frontend/`) from its current dark slate/indigo theme to the light, soft, modern design described here. **This is a visual redesign only.** Keep every route, API call, auth flow, SSE stream, state hook and behaviour exactly as they are. Follow `CLAUDE.md`: no comments in code, production quality, **plan first, then execute**, be token-efficient. Read `AGENTS.md` too, and check `node_modules/next/dist/docs/` before you touch any Next.js API.

---

## 0. Ground Rules

1. **Plan first.** Before editing anything, read `globals.css`, `tailwind.config.ts`, `app/layout.tsx`, every file in `components/ui/`, and the layout components. Then post a short plan listing the files you'll touch, in order.
2. **Don't change behaviour:** leave `lib/api.ts`, `lib/auth.tsx`, `lib/sse.ts`, `lib/errors.ts`, `types/api.ts` and every data-fetching `useEffect` or handler alone. Only change JSX structure where the layout calls for it, plus `className`s and styling.
3. **Tokens only.** Never hard-code a hex value in a component. Use the Tailwind theme names from §2.
4. **Don't add new dependencies** except a font source if `next/font/google` can't provide Geist (see §2.3). Charts stay on **Recharts**.
5. Work on a branch called `redesign/cool-light` and commit in this order: tokens → primitives → layout → pages.
6. Light theme only. Remove the dark-mode values; don't build a toggle.

---

## 1. Design Intent

- **Feel:** calm, cool and light. The colors are soft so it's easy on the eyes, with lots of whitespace.
- **Ground:** a pale blue-grey page (`#F4F6FA`) with white cards and thin 1px borders. Avoid heavy shadows.
- **One accent color:** a muted indigo (`#4453B4`). Use it for the active nav item, primary buttons, icon tiles, chart marks, section eyebrows and the logo mark. Nowhere else.
- **Type:**
  - **Geist** for all UI text.
  - **Geist Mono** for numbers, file paths, PR numbers, labels and metadata.
  - **Instrument Serif italic** for one or two accent words, only on the marketing pages and the big metric number.
- **Remove these from the current UI:**
  - The `bg-indigo-600/10 blur-[120px]` glow.
  - The `bg-gradient-to-r … bg-clip-text` gradient headline.
  - Dark `slate-900` surfaces and `ring-inset` glows.
  - The `→` text arrows (replace them with SVG icons).
  - Emoji, if there are any.

---

## 2. Design Tokens

### 2.1 Colors

| Tailwind name | Hex | Use |
|---|---|---|
| `bg` | `#F4F6FA` | Page background, inner stat chips |
| `surface` | `#FFFFFF` | Cards, sidebar, inputs, secondary buttons |
| `surface-muted` | `#F7F9FC` | Diff file headers, inset panels |
| `surface-tint` | `#E9EDF5` | Segmented tab track, CTA block |
| `track` | `#EEF1F6` | Progress / bar tracks, row dividers |
| `line` | `#E1E6EE` | Default 1px border |
| `line-strong` | `#D8DEE8` | Secondary button border |
| `grid` | `#F0F2F6` | Chart gridlines, table row borders |
| `ink` | `#1B2433` | Headings, primary text, dark button |
| `ink-2` | `#475467` | Body text, inactive nav |
| `ink-3` | `#5B6678` | Secondary lines in tiles |
| `ink-muted` | `#667085` | Mono labels, timestamps, axis text |
| `ink-faint` | `#98A2B3` | Diff line numbers, decorative arrows only (never body text) |
| `accent` | `#4453B4` | Accent |
| `accent-hover` | `#2E3A86` | Link / button hover |
| `accent-soft` | `#E9ECFA` | Active nav bg, icon tile bg, selected filter bg |

**Status and severity colors.** These are reserved for status and severity. Always show them as a pill with a text label, never as color alone.

| Name | Background | Text | Use |
|---|---|---|---|
| `critical` | `#FBEAE8` | `#A8322A` | Critical severity, Failed status, diff deletions (text `#7A2620`) |
| `high` | `#FCEFE0` | `#A35A12` | High severity |
| `medium` | `#F6F0D8` | `#7A6510` | Medium severity |
| `low` | `#E7EEF5` | `#3F6283` | Low severity |
| `success` | `#E3F2EA` | `#2F7D5B` | Completed status, Live indicator (dot `#3D9A72`), diff additions (text `#1F5A40`) |
| `running` | `accent-soft` | `accent` | Running / Pending status |

**Accent alternatives.** These are optional. To switch, swap only `--accent`, `--accent-hover` and `--accent-soft`:

| Name | accent | accent-soft |
|---|---|---|
| Indigo (default) | `#4453B4` | `#E9ECFA` |
| Steel blue | `#3E5F86` | `#E4ECF5` |
| Teal | `#2F6F6A` | `#E1EFED` |
| Periwinkle | `#5A5A9E` | `#ECECF7` |

### 2.2 `globals.css` (replace the current `:root` and the scrollbar colors)

```css
:root {
  --bg: #F4F6FA;
  --surface: #FFFFFF;
  --surface-muted: #F7F9FC;
  --surface-tint: #E9EDF5;
  --track: #EEF1F6;
  --line: #E1E6EE;
  --line-strong: #D8DEE8;
  --grid: #F0F2F6;
  --ink: #1B2433;
  --ink-2: #475467;
  --ink-3: #5B6678;
  --ink-muted: #667085;
  --ink-faint: #98A2B3;
  --accent: #4453B4;
  --accent-hover: #2E3A86;
  --accent-soft: #E9ECFA;
  --background: var(--bg);
  --foreground: var(--ink);
}

html { scroll-behavior: smooth; }

body {
  background-color: var(--bg);
  color: var(--ink);
  font-family: var(--font-geist), system-ui, sans-serif;
  font-size: 15px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}

::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--line-strong); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--ink-faint); }

:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
```

Keep the existing `spin` and `pulse-dot` keyframes and the toast and alert animations.

### 2.3 Fonts (in `app/layout.tsx`)

- Load **Geist**, **Geist Mono** and **Instrument Serif** (italic, weight 400) with `next/font/google`. Expose them as CSS variables `--font-geist`, `--font-geist-mono` and `--font-serif`, and put the variable classes on `<html>`.
- If the installed Next version's `next/font/google` doesn't include Geist, use the official `geist` npm package (`geist/font/sans` and `geist/font/mono`) instead. That's the only new dependency allowed.
- **Don't use** Inter, Roboto, Arial or the current `ui-sans-serif` stack.

### 2.4 `tailwind.config.ts` → `theme.extend`

```ts
colors: {
  background: "var(--background)",
  foreground: "var(--foreground)",
  bg: "var(--bg)",
  surface: { DEFAULT: "var(--surface)", muted: "var(--surface-muted)", tint: "var(--surface-tint)" },
  track: "var(--track)",
  line: { DEFAULT: "var(--line)", strong: "var(--line-strong)" },
  grid: "var(--grid)",
  ink: { DEFAULT: "var(--ink)", 2: "var(--ink-2)", 3: "var(--ink-3)", muted: "var(--ink-muted)", faint: "var(--ink-faint)" },
  accent: { DEFAULT: "var(--accent)", hover: "var(--accent-hover)", soft: "var(--accent-soft)" },
  critical: { bg: "#FBEAE8", fg: "#A8322A", ink: "#7A2620" },
  high: { bg: "#FCEFE0", fg: "#A35A12" },
  medium: { bg: "#F6F0D8", fg: "#7A6510" },
  low: { bg: "#E7EEF5", fg: "#3F6283" },
  success: { bg: "#E3F2EA", fg: "#2F7D5B", dot: "#3D9A72", ink: "#1F5A40" },
},
fontFamily: {
  sans: ["var(--font-geist)", "system-ui", "sans-serif"],
  mono: ["var(--font-geist-mono)", "ui-monospace", "monospace"],
  serif: ["var(--font-serif)", "Georgia", "serif"],
},
borderRadius: { lg: "10px", xl: "14px", "2xl": "20px", "3xl": "24px", "4xl": "28px", "5xl": "32px" },
maxWidth: { content: "1200px" },
```

Keep the existing `keyframes` and `animation` entries.

### 2.5 Type Scale

| Role | Classes |
|---|---|
| Marketing H1 | `text-[clamp(42px,6vw,72px)] leading-[1.03] tracking-[-0.035em] font-medium` |
| Marketing H2 | `text-[42px] leading-[1.1] tracking-[-0.03em] font-medium` (≈32px on mobile) |
| Page title (topbar) | `text-2xl tracking-[-0.02em] font-medium` |
| Review title | `text-[30px] leading-tight tracking-[-0.025em] font-medium` |
| Card heading | `text-[17px] font-medium` |
| Feature card H3 | `text-xl tracking-[-0.015em] font-medium` |
| Body | `text-[15px] text-ink-2` |
| Lead (hero) | `text-lg font-light text-ink-2` |
| KPI value | `text-[32px] tracking-[-0.02em] font-medium leading-tight` |
| Hero metric | `text-[64px] tracking-[-0.04em] font-medium leading-none` |
| Mono label | `font-mono text-xs uppercase tracking-[0.08em] text-ink-muted` |
| Eyebrow | `font-mono text-[13px] text-accent`, written as `01 — The pipeline` |
| Mono meta | `font-mono text-[13px] text-ink-2` |

- Headings are **weight 500**. Never use 600/700 on headings; 600 is only for the "noto" wordmark.
- **Serif accent:** `<span className="font-serif italic font-normal text-accent">thinks</span>`. Use it at most twice per page and only on marketing pages and the hero metric's `%`.

---

## 3. Primitives (`components/ui/*`)

Restyle these in place and keep their prop APIs.

| Component | Spec |
|---|---|
| **Button** `primary` | `bg-accent text-white hover:bg-accent-hover rounded-[12px] px-[22px] py-3.5 text-[15px] font-medium` (size `lg`), with smaller sizes in the same style. Min height 44px. |
| **Button** `secondary` | `bg-surface border border-line-strong text-ink hover:bg-surface-muted` |
| **Button** `dark` (new variant) | `bg-ink text-white hover:bg-ink/90` |
| **Button** `ghost` | `text-ink-2 hover:bg-bg` |
| **Card** | `bg-surface border border-line rounded-3xl` (24px). Padding is set by the caller (22–28px). No shadow. |
| **Badge** | `inline-flex rounded-full px-2.5 py-1 text-xs font-medium` using the status/severity pairs. Neutral variant: `border border-line text-ink-2`. |
| **Input / Select** | `bg-surface border border-line-strong rounded-xl px-3.5 py-2.5 text-[15px] placeholder:text-ink-muted focus:border-accent focus:ring-2 focus:ring-accent-soft` |
| **Dialog** | panel `bg-surface rounded-4xl border border-line p-7`; overlay `bg-ink/20 backdrop-blur-sm` |
| **Skeleton** | `bg-track animate-pulse rounded-2xl` |
| **Alert / LoadError / Toast** | `rounded-2xl border` with the soft status bg/fg pairs. Toast: `bg-surface border-line`, with an accent progress bar. |

**Recurring patterns.** Add these as small components where they'd be duplicated:

- **IconTile:** `h-11 w-11 rounded-[12px] bg-accent-soft text-accent flex items-center justify-center`, holding a 22px stroke icon (`strokeWidth 1.8`, round caps and joins).
- **StatTile:** `bg-surface border border-line rounded-2xl p-[22px] flex flex-col gap-1.5` → mono label, KPI value, sub-line `text-[13px] text-ink-3`.
- **StatChip** (the review header metrics): `bg-bg rounded-xl px-4 py-3.5` → mono label 11px, then a `font-mono text-[17px] font-medium` value.
- **SegmentedTabs:** track `bg-surface-tint rounded-[14px] p-1 flex gap-1`; tab `rounded-[10px] px-[18px] py-2.5 text-sm font-medium`; active `bg-surface text-ink`, inactive `text-ink-2`. Use `role="tablist"`/`role="tab"` with `aria-selected`.
- **FilterPill:** `rounded-full px-3.5 py-2 text-[13px] font-medium border`; selected `border-accent bg-accent-soft text-accent`, otherwise `border-line-strong bg-surface text-ink-2`.
- **ConfidenceMeter:** a `w-16 h-1.5 rounded-full bg-track` track with an `bg-accent` fill at `score%`, followed by `font-mono text-xs` showing the score.
- **LiveIndicator:** pill `bg-success-bg text-success-fg` plus a 7px `bg-success-dot` dot (keep `animate-pulse-dot`).

---

## 4. Layout

### 4.1 Logo (`components/brand/logo.tsx`)
- The mark is a 30×30 square, `rounded-[9px] bg-accent text-white`, holding a 16px stroke "N" glyph (`<path d="M6 18V6l12 12V6"/>`, stroke-width 2.2).
- The wordmark is **lowercase** `noto`, `font-semibold text-[17px] tracking-[-0.01em] text-ink`.

### 4.2 Marketing navbar (`layout/navbar.tsx`)
- `sticky top-0 z-10 bg-bg/85 backdrop-blur-md border-b border-line`.
- Inner row: `max-w-content mx-auto px-6 py-4 flex flex-wrap items-center justify-between gap-4`.
- Links are pills: `rounded-full px-3.5 py-2.5 text-sm text-ink-2 hover:bg-surface`.
- **Get started** is a `bg-ink text-bg` pill.

### 4.3 Sidebar (`layout/sidebar.tsx`)
- `w-[232px] bg-surface border-r border-line px-3.5 py-5 flex flex-col gap-6`.
- No fixed `h-screen` on mobile. Under `md`, the sidebar collapses into a top bar with a menu button (`aria-expanded`).
- Nav items: `flex items-center gap-2.5 rounded-[10px] px-3 py-2.5 text-sm`.
  - Active: `bg-accent-soft text-accent font-medium`.
  - Inactive: `text-ink-2 hover:bg-bg hover:text-ink`.
  - Icons are 18px, stroke-width 1.8.
- The user block is pinned to the bottom: `mt-auto rounded-xl bg-bg p-3`, with a 32px avatar circle (`bg-line text-ink-2`), the name at 13px/500 and the workspace name at 12px `text-ink-muted`.

### 4.4 Dashboard topbar (`layout/dashboard-navbar.tsx`)
- `px-8 py-5 border-b border-line flex flex-wrap items-center justify-between gap-3`.
- Left: a mono breadcrumb/eyebrow (`font-mono text-xs text-ink-muted`) above the page title.
- Right: page actions (LiveIndicator, a secondary range button, the primary action).

### 4.5 Dashboard content (`app/dashboard/layout.tsx`)
- `main`: `px-8 pt-7 pb-12 max-w-content w-full flex flex-col gap-6`.
- The outer shell is `flex` with sidebar + content (`flex-1 min-w-0`).

---

## 5. Pages

### 5.1 Landing (`app/(marketing)/page.tsx` + `components/landing/*`)
Container is `max-w-content mx-auto px-6`, with sections spaced `pb-[104px]` apart.

1. **Hero** (`hero.tsx`): a two-column `flex flex-wrap items-center gap-14`, `pt-24 pb-[88px]`.
   - **Left column:**
     - Status pill: white, `border-line`, with a green dot and the text "Multi-agent · Eval-driven · Cost-aware".
     - H1: "Code review that *thinks* before it comments.", with "thinks" in the serif accent.
     - Lead paragraph.
     - Buttons: primary **Get started free** + secondary **Try as guest**. Keep the `handleGuest` logic and the token-aware "Open dashboard" branch.
     - Fine print: `text-[13px] text-ink-muted`.
   - **Right column:** a white `rounded-3xl` "review preview" card.
     - Header row: `PR #142` in mono, the repo name, and a Completed badge.
     - A small diff block: mono 12.5px, with a red-tinted deleted line and a green-tinted added line.
     - A finding block (`bg-surface-muted rounded-xl p-4`): Critical + Security badges, "confidence 94", a one-line finding, and **Auto-fix** / **Mark false positive** buttons.
     - This card is static and decorative. Mark it `aria-hidden` or give it a label, and make sure its buttons aren't focusable (render them as spans).
   - **Delete** the blurred glow div and the gradient text.
2. **Pipeline** (new component `pipeline.tsx`): the eyebrow "01 — The pipeline", then H2 "Every agent has one focused job.", then a white `rounded-4xl p-9` card with a wrapping flex row of nodes joined by arrow SVGs (`stroke ink-faint`):
   - `PR opened` (bg chip)
   - `Planner + RAG` (white, `border-line-strong`)
   - A 2×2 group on `bg-accent-soft` holding Security / Bugs / Performance / Style
   - `Synthesizer`
   - `Confidence judge` (solid `bg-accent text-white`)

   Each node has a mono 11px uppercase caption above its name (WEBHOOK, PLAN, MERGE, FILTER).
3. **Features** (`features.tsx`): the eyebrow "02 — Features", then a grid `grid-cols-[repeat(auto-fit,minmax(300px,1fr))] gap-5`.
   - Each card: white, `rounded-3xl p-[30px] gap-3`, with an IconTile, an H3 and the body in `text-ink-2`.
   - Keep the existing six features' content. Update the card styling only, and swap the dark-theme icon wrappers for IconTile.
4. **How it works** (`how-it-works.tsx`): the eyebrow "03 — How it works", then three white cards in an `<ol>`. Each step number is a 40px serif-italic `text-accent` numeral (1, 2, 3). Remove the arrow characters.
5. **CTA** (`cta.tsx`): a `bg-surface-tint rounded-5xl p-[clamp(40px,6vw,80px)]` block in a wrapping flex row. On the left, an H2 with a serif accent word plus a line of sub-copy. On the right, a dark **Get started free** button and a secondary **View on GitHub** button.
6. **Footer:** `text-[13px] text-ink-muted`, with "© {year} Noto" on the left and a mono stack line on the right.
7. **Login** (`login/page.tsx`, `auth-form.tsx`): a centered white `rounded-4xl` card, max-w 420px, `p-8`. Logo at the top, the H1 at 24px/500, inputs per §3, a full-width primary button, and the guest link as a secondary button. Keep all the validation and error alerts.

### 5.2 Overview (`app/dashboard/page.tsx`)
- Topbar actions: LiveIndicator, a "Last 14 days" secondary button, and a primary "Add repository" button that opens the existing `add-repo-dialog`.
- **`stats-cards.tsx`:** four StatTiles in `grid-cols-[repeat(auto-fit,minmax(210px,1fr))] gap-4`: Reviews, Findings posted (sub-line: "N filtered by judge"), Avg cost, Avg time.
- A row of `flex flex-wrap gap-5`:
  - **`review-chart.tsx`** (`flex-[2_1_480px]`, Card `p-6`): the title "Reviews per day" plus a muted peak note.
  - **`top-repos.tsx`** (`flex-[1_1_300px]`): each repo is a mono name and count, with a 6px `bg-track` bar filled `bg-accent` at the share of the max.
- **`recent-reviews.tsx`:** a Card with a header row ("Recent reviews" + a "View all" link) and a table inside `overflow-x-auto` (min-w 720px).
  - Header cells: mono 11px uppercase `text-ink-muted`.
  - Each row is a full-row link to the review: PR title (500) with the repo in mono 12px underneath, a status Badge, a findings summary ("3 · 1 critical"), cost and time in mono, and a relative time.
  - Rows use `border-b border-grid hover:bg-surface-muted`.

### 5.3 Reviews list (`app/dashboard/reviews/page.tsx`, `review-table.tsx`)
- Use the same table style as Recent reviews.
- Filters go in one wrapping row above the table, built from FilterPills and Select.

### 5.4 Review detail (`app/dashboard/reviews/[id]/page.tsx`)
- **Topbar:** a mono "← Reviews" back link above the "Review detail" title. On the right: `ReplayButton` (secondary, with a rotate icon) and `AutoFixButton` (primary, with a lightning icon, labelled "Open auto-fix PR"). Keep their logic.
- **Header card** (`rounded-3xl p-7 gap-[22px]`):
  - The repo in mono, plus a StatusBadge.
  - The title "#{pr_number} · {title or summary first line}" in the Review title style.
  - The summary at `max-w-[760px] text-ink-2`.
  - A grid of StatChips (`repeat(auto-fit,minmax(130px,1fr)) gap-3`): Cost, Duration, Tokens in, Tokens out, Findings, and **Filtered** (only when > 0).
- **Tabs:** SegmentedTabs for Findings (n) / Diff / Trace. Replace the current hand-rolled buttons.
- **Findings tab:**
  - A wrapping row of FilterPills (All, Critical, High, Medium, Low) drives the existing `severityFilter` state.
  - **`finding-card.tsx`:** white `rounded-2xl p-[22px] gap-3`.
    - Top row: severity Badge, category Badge (neutral), and `file:line` in mono 13px, with a ConfidenceMeter pushed right (`ml-auto`) that only shows when `confidence_score != null`.
    - The finding body at 15px `text-ink`.
    - Secondary buttons for the existing feedback actions, plus a "View on GitHub →" text link.
- **Diff tab** (`diff-view.tsx`, `diff-file.tsx`):
  - Each file is a white `rounded-2xl overflow-hidden` card. The header (`bg-surface-muted border-b border-track px-5 py-3.5`) has the path in mono and the `+n −n` count.
  - Lines are mono 13px with `leading-[1.8]`.
    - Added lines: `bg-success-bg text-success-ink`.
    - Removed lines: `bg-critical-bg text-critical-ink`.
    - Context lines: `text-ink-2`.
    - Line numbers: `text-ink-faint w-9 text-right`.
  - Inline findings appear under their line as soft severity callouts (`rounded-xl px-4 py-3.5`), in the severity's bg/fg colors with the label first.
- **Trace tab** (`trace-view.tsx`, `trace-timeline.tsx`, `span-card.tsx`):
  - A Card with the title "Agent trace" and a mono summary on the right ("38.2s · $0.042 · 9 spans").
  - It's a waterfall. Each row is `grid-cols-[150px_minmax(0,1fr)_90px] gap-3.5`: the node name in mono, then a 22px `bg-bg rounded-md` track holding an absolutely positioned `bg-accent rounded` bar (left = start / total, width = duration / total), then the duration in mono on the right.
  - Error spans use the `critical` colors for the bar and show an error badge.
  - Clicking a row expands the existing `span-card` payload view, styled as a `bg-surface-muted rounded-xl` mono block.
- **`replay-diff.tsx`:** kept / added / dropped counts as StatChips. Change rows use `success` (added), `critical` (dropped) or neutral (kept) badges.

### 5.5 Repositories (`repositories/page.tsx`, `repo-table.tsx`, `add-repo-dialog.tsx`)
- Same table style as the reviews tables.
  - The repo name is `owner/repo` in mono.
  - Active and webhook status are Badges (`success` / neutral).
  - Actions are ghost buttons.
- The add dialog follows §3. "Add repository" is the primary action in the topbar.

### 5.6 Metrics (`metrics/page.tsx`, `components/metrics/*`)
- **Topbar:** the eyebrow "Metrics" and the title "Review accuracy" on the left; SegmentedTabs **Usage / Accuracy** on the right, wired to the existing tab state.
- **Accuracy tab** (`accuracy-tab.tsx`):
  - **Hero metric card** (`flex-[1_1_320px] p-7`):
    - A mono label "Acceptance rate".
    - The value at 64px. Its `%` sign uses the serif italic accent.
    - A caption.
  - Beside it, three StatTiles: False positives, Feedback signals, Patterns suppressed (from `overall_false_positive_rate`, `total_feedback` and `suppressed_patterns`).
  - **Weekly acceptance rate** (`trend-chart.tsx`, `flex-[3_1_480px]`): see §6.
  - **Acceptance by category** (`flex-[2_1_320px]`): one row per category. Each row has the name on the left and `{rate}% · {total} rated` in mono on the right, above an 8px `bg-track` bar filled `bg-accent` at the rate.
  - **Top false-positive patterns:** a Card with a list of rows (`border-t border-track py-4`): the pattern text, a category Badge (neutral) and `×{count}` in mono.
- **Usage tab** (`kpi-cards.tsx`, `feedback-chart.tsx`): restyle with the StatTile and Card patterns. Same rules.

---

## 6. Charts (Recharts)

Every chart here has a **single series**, so it uses the **accent only**. No rainbow palettes, and never a second y-axis.

| Setting | Value |
|---|---|
| Grid | `<CartesianGrid vertical={false} stroke="var(--grid)" />` |
| Axes | `axisLine={false} tickLine={false}`, tick `fill: var(--ink-muted)`, `fontSize: 11`, mono font |
| Bars | `fill="var(--accent)"` at 0.7 opacity; the latest/highlighted bar at 1.0. `radius={[4,4,0,0]}`, `barCategoryGap` ≈ 20% |
| Line | `stroke="var(--accent)" strokeWidth={2} dot={{ r: 4, fill: "var(--accent)", stroke: "#fff", strokeWidth: 2 }}` |
| Labels | Direct-label only the last point (e.g. "86%") in `ink`; no number on every point |
| Tooltip | White `rounded-xl border border-line px-3 py-2` content, text in `ink`/`ink-2` (not series-colored), `cursor={{ fill: "var(--bg)" }}` for bars and a thin `var(--line-strong)` crosshair for lines |
| Container | `ResponsiveContainer` height 200–220 inside a Card with a heading row (title left, muted note right) |
| A11y | Wrap each chart in `role="img"` with a descriptive `aria-label`, and keep a visually hidden table or summary for screen readers |

---

## 7. Responsive & Motion

- Must work at **360 / 768 / 1024 / 1440px** with no horizontal page scroll. Wide tables scroll inside their own box.
- Under `md`:
  - The sidebar becomes a top bar with a menu toggle.
  - Topbar actions wrap.
  - Page padding drops to `px-4`.
  - Marketing H2 drops to about 32px.
  - Section spacing drops to about 72px.
- Motion stays subtle:
  - Card hover is `hover:border-line-strong` (plus `-translate-y-0.5` on marketing cards only), with `transition-colors duration-200`.
  - Keep the existing toast and alert animations.
  - Respect `prefers-reduced-motion`.

## 8. Accessibility

- Text contrast is at least 4.5:1. The tokens above pass on `bg`/`surface`, so don't lighten `ink-muted`, and never use `ink-faint` for readable text.
- Use real `<button>` and `<Link>` elements. Icon-only buttons need an `aria-label`. Decorative SVGs get `aria-hidden`.
- Severity and status always show a text label, never color alone.
- Every interactive element shows a visible `:focus-visible` ring.

---

## 9. Execution Order & Done Criteria

1. Tokens: `globals.css`, `tailwind.config.ts`, fonts in `app/layout.tsx`.
2. Primitives: `components/ui/*`, plus the new IconTile, StatTile, StatChip, SegmentedTabs, FilterPill and ConfidenceMeter.
3. Layout: logo, navbar, sidebar, dashboard-navbar, footer, dashboard layout.
4. Pages: Landing → Login → Overview → Reviews → Review detail → Repositories → Metrics.
5. Sweep: `grep -rE "slate-|indigo-|violet-|bg-\[#|text-\[#|gradient" frontend/src` should return nothing.
6. Verify: run `npm run build` with zero type errors, check every route with the guest demo data at 360px and 1440px, and confirm SSE live updates, auto-fix, replay, feedback actions and the auth redirects all still work.

**Acceptance checklist**
- [ ] Page bg is `#F4F6FA`; cards are white with 1px `#E1E6EE` borders; no glows, gradients or dark surfaces remain.
- [ ] Geist, Geist Mono and Instrument Serif are loaded; numbers, paths and labels are mono.
- [ ] Indigo is the only accent; severity/status colors appear only as labelled pills.
- [ ] The sidebar active state is `accent-soft` / `accent`.
- [ ] The review detail has SegmentedTabs, FilterPills, ConfidenceMeters and the trace waterfall.
- [ ] All charts are single-hue accent with recessive grids and no dual axes.
- [ ] No behaviour, API or route changes; the build passes; no code comments added.
