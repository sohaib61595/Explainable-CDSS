---
name: Clinical Decision Support System
colors:
  surface: '#f8f9ff'
  surface-dim: '#ccdbf4'
  surface-bright: '#f8f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eff4ff'
  surface-container: '#e6eeff'
  surface-container-high: '#dde9ff'
  surface-container-highest: '#d5e3fd'
  on-surface: '#0d1c2f'
  on-surface-variant: '#3e4947'
  inverse-surface: '#233144'
  inverse-on-surface: '#ebf1ff'
  outline: '#6e7977'
  outline-variant: '#bdc9c6'
  surface-tint: '#006a63'
  primary: '#005c55'
  on-primary: '#ffffff'
  primary-container: '#0f766e'
  on-primary-container: '#a3faef'
  inverse-primary: '#80d5cb'
  secondary: '#006399'
  on-secondary: '#ffffff'
  secondary-container: '#7bc2ff'
  on-secondary-container: '#004f7b'
  tertiary: '#863b00'
  on-tertiary: '#ffffff'
  tertiary-container: '#ac4d01'
  on-tertiary-container: '#ffe4d7'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#9cf2e8'
  primary-fixed-dim: '#80d5cb'
  on-primary-fixed: '#00201d'
  on-primary-fixed-variant: '#00504a'
  secondary-fixed: '#cde5ff'
  secondary-fixed-dim: '#94ccff'
  on-secondary-fixed: '#001d32'
  on-secondary-fixed-variant: '#004b74'
  tertiary-fixed: '#ffdbca'
  tertiary-fixed-dim: '#ffb68e'
  on-tertiary-fixed: '#331200'
  on-tertiary-fixed-variant: '#763300'
  background: '#f8f9ff'
  on-background: '#0d1c2f'
  surface-variant: '#d5e3fd'
typography:
  display-lg:
    fontFamily: Work Sans
    fontSize: 2rem
    fontWeight: '700'
    lineHeight: 2.5rem
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Work Sans
    fontSize: 1.5rem
    fontWeight: '600'
    lineHeight: 2rem
    letterSpacing: -0.01em
  headline-lg-mobile:
    fontFamily: Work Sans
    fontSize: 1.25rem
    fontWeight: '600'
    lineHeight: 1.75rem
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Work Sans
    fontSize: 1.25rem
    fontWeight: '600'
    lineHeight: 1.75rem
  headline-sm:
    fontFamily: Work Sans
    fontSize: 1.125rem
    fontWeight: '600'
    lineHeight: 1.5rem
  title-md:
    fontFamily: Work Sans
    fontSize: 1rem
    fontWeight: '600'
    lineHeight: 1.375rem
  body-lg:
    fontFamily: Work Sans
    fontSize: 1rem
    fontWeight: '400'
    lineHeight: 1.5rem
  body-md:
    fontFamily: Work Sans
    fontSize: 0.875rem
    fontWeight: '400'
    lineHeight: 1.25rem
  body-sm:
    fontFamily: Work Sans
    fontSize: 0.75rem
    fontWeight: '400'
    lineHeight: 1.125rem
  data-metric:
    fontFamily: JetBrains Mono
    fontSize: 1.75rem
    fontWeight: '600'
    lineHeight: 2rem
    letterSpacing: -0.03em
  data-tabular:
    fontFamily: JetBrains Mono
    fontSize: 0.875rem
    fontWeight: '500'
    lineHeight: 1.25rem
  label-md:
    fontFamily: Work Sans
    fontSize: 0.75rem
    fontWeight: '600'
    lineHeight: 1rem
    letterSpacing: 0.05em
  label-sm:
    fontFamily: Work Sans
    fontSize: 0.6875rem
    fontWeight: '600'
    lineHeight: 0.875rem
    letterSpacing: 0.04em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-mobile: 0.5rem
  margin: 1rem
  margin-mobile: 0.75rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

This design system is engineered specifically for primary care general practitioners and emergency department triage officers operating in resource-constrained clinical settings across Pakistan and South Asia. The visual and functional philosophy is rooted in **Clinical Utilitarianism and Critical Legibility**: an uncompromising, low-cognitive-load environment that delivers rapid, interpretable triage under extreme cognitive strain, low-spec displays, fluctuating ambient sunlight, and intermittent connectivity.

### Visual Style
- **High-Information Density & Tonal Stratification:** Replaces decorative white space with compact, scannable data surfaces. Clinical parameters are grouped into tightly bound visual compartments with crisp, structured boundaries.
- **Multilingual Orthography:** Bi-directional parity ensuring Latin medical terminology and Urdu medical phrasing (Naskh script for UI/data legibility) cohere seamlessly across alignment, typographic scale, and visual priority.
- **Interpretable Semantics:** Model rationales and risk classifications never rely solely on color. Every status pairs an ISO-standard safety shape with high-contrast luminance differentials and tactile physical patterns (e.g., 45° diagonal hatching for missing or insufficient telemetry).
- **Zero Distraction:** Elimination of non-semantic elevations, saturated decorative fills, and motion effects to prevent clinician fatigue during long shift cycles.

## Colors

The system uses a calibrated clinical palette designed to pass WCAG 2.2 AA (minimum 4.5:1 for body copy; 3.0:1 for graphical UI elements and large text) even on uncalibrated, washed-out TN/IPS monitors common in rural health units.

### Functional Palette Matrix

#### Primary & Brand Tokens
- **Clinical Teal (`#0F766E`):** Primary interactive triggers, active navigation tabs, and system confirmations. High contrast against white (`4.54:1`).
- **Clinical Teal Dark (`#115E59`):** Focused and pressed states (`5.86:1`).
- **Teal Surface Tint (`#F0FDFA`):** Low-contrast selection states and mild categorical chips.

#### Neutral Slate Foundation
- **Canvas Base (`#F8FAFC`):** Low-glare, cool clinical background minimizing screen reflection.
- **Surface Elevation 1 (`#FFFFFF`):** High-density cards and input fields.
- **Border Default (`#CBD5E1`):** Minimum `3:1` graphical boundary against white/canvas.
- **Text Primary (`#0F172A`):** Deep slate-black providing `15.4:1` contrast on white for vital clinical stats.
- **Text Secondary (`#334155`):** Sub-labels, non-critical telemetry (`9.6:1`).
- **Text Muted (`#475569`):** Metadata, timestamps, reference intervals (`6.3:1`).

#### Sequential Triage & Risk Stratification
Color is strictly secondary to luminance and iconographic state. Risk steps use monotonic luminance reduction:
- **Low Risk / Safe (`#134E4A` text, `#CCFBF1` surface):** Calibrated deep pine teal; non-alarming, stable. Icon: Circle (●).
- **Moderate Risk / Observe (`#92400E` text, `#FEF3C7` surface):** High-contrast ochre-amber; requires monitoring within 30 minutes. Icon: Triangle (▲).
- **High Risk / Immediate Triage (`#991B1B` text, `#FEE2E2` surface):** Deep crimson; immediate intervention. Icon: Inverted Triangle / Octagon (🛑/▼).
- **Insufficient / Missing Data (`#475569` text, `hatch-pattern-slate`):** 45° diagonal alternating line pattern (2px `#CBD5E1` line, 4px `#F1F5F9` gap). Indicates missing telemetry or uncollected lab inputs without false-negative bias.

## Typography

Typographic hierarchy enforces unambiguous readability across rapid diagnostic scans.

### Font Pairing Rationale
- **Work Sans (Primary UI & Latin Prose):** A robust humanist grotesque with open counters and large x-height that prevents letter-clustering under screen degradation or low-resolution rendering.
- **JetBrains Mono (Telemetry & Metrics):** Utilized exclusively for physiological parameters, dosage values, blood pressure, SPO2, pulse, and laboratory reference bands. Enforces fixed tabular alignments (`font-variant-numeric: tabular-nums`) so clinicians can vertically scan fluctuating values without horizontal jitter.
- **Naskh Urdu System Typeface Fallback (`Noto Sans Arabic` / `Gulzar`):** When rendering Urdu triage summaries or clinical explanation ribbons, fallback typography switches from Nastaliq (which requires oversized leading and irregular vertical bounds) to modern Naskh. Naskh maintains predictable horizontal metrics, compatible baselines, and structured density fitting inside 32px clinical data rows.

### Multilingual Type Rules
1. **Vertical Metrics in RTL:** Increase line-height by 25% whenever script switches to Urdu (e.g., `body-md` increases from `1.25rem` to `1.5rem`) to accommodate high-frequency diacritics without line overlap.
2. **Text Sizing Floor:** Text never drops below `0.6875rem` (11px). Telemetry data values must never drop below `0.875rem` (14px).

## Layout & Spacing

A strict **4px modular grid** drives spatial planning. High-resource whitespace is explicitly avoided to maximize single-screen triage assessment without excessive scrolling.

### Layout Model
- **Grid Architecture:** 12-column fluid grid on desktop (`>1024px`), 8-column grid on tablets (`768px - 1023px`), and 4-column structured stack on mobile field-workstations (`<767px`).
- **Split-Screen Dual Triage Deck (Desktop/Tablet):** 
  - Left column (40% width): Patient vitals, historical trajectory, and risk-factor checklist.
  - Right column (60% width): CDSS interpretable model predictions, explainability tree (SHAP/Feature weights), differential diagnoses, and protocol recommendations.
- **Mobile Reflow:** In mobile view, the split collapses into an accordion deck where high-risk alerts lock permanently to the upper 64px viewport sticky header.

### Dense Padding Constraints
- Card headers and clinical lists use `space-sm` (8px) vertical gaps and `space-md` (12px) horizontal insets.
- Telemetry clusters use `space-xs` (4px) internal grouping to prevent visual fragmentation between value and measurement unit (e.g., `120` and `mmHg`).

## Elevation & Depth

To maintain high contrast and eliminate rendering artifacts on low-end hardware, depth is represented through **tonal borders and low-contrast surface strata** rather than diffused drop shadows.

### Elevation Hierarchy
1. **Base Tier (Ground):** `#F8FAFC` — Outer framing canvas.
2. **Card / Structural Units (Level 1):** `#FFFFFF` — Inset with a crisp 1px solid border (`#CBD5E1`). No drop shadow.
3. **Active Focus / Triage Escalation (Level 2):** `#FFFFFF` bordered with 2px solid `#0F766E` (Primary Teal) or `#991B1B` (High Risk).
4. **Modal / Critical Alerts (Level 3 - Intervention Required):** `#FFFFFF` bordered with 2px solid `#0F172A`, anchored with a crisp directional hard offset: `0px 4px 0px 0px rgba(15, 23, 42, 0.15)`.

Blur-based shadows are prohibited across all standard patient summary components.

## Shapes

The design system maintains a **Soft Architectural Shape Profile** (`roundedness: 1`, baseline 4px / `0.25rem`). Sharp precision communicates clinical rigor, prevents waste of usable interactive surface area, and simplifies rendering.

- **Buttons, Text Inputs, and Segmented Selectors:** `0.25rem` (4px).
- **Cards, Collapsible Clinical Panels, Dialog Containers:** `0.5rem` (8px) (`rounded-lg`).
- **Telemetry Chips and Triage Risk Glyphs:** `0.125rem` (2px) or strictly squared badges to retain maximum text-to-boundary space.
- **Round Elements:** Strictly reserved for circular status indicators (e.g., low-risk confirmation dot) and triage radio controls.

## Components

### 1. Buttons
- **Primary Clinical Action:** Background `#0F766E`, text `#FFFFFF`, border none, border-radius `4px`, height `36px` (`44px` on mobile), font weight `600`. Hover/Focus: `#115E59` with a 2px outline offset in `#0F766E`.
- **Secondary Action:** Background `#FFFFFF`, text `#0F766E`, 1px solid `#0F766E`.
- **Critical / Emergency Override:** Background `#991B1B`, text `#FFFFFF`, font weight `700`, preceded by `[!]` or warning icon.
- **Disabled State:** Background `#E2E8F0`, text `#64748B`, 1px solid `#CBD5E1`.

### 2. Clinical Data Chips & Risk Glyphs
- **Risk Badge - High:** Border 1px solid `#991B1B`, background `#FEE2E2`, text `#991B1B`. Icon prefix: `▼ HIGH`.
- **Risk Badge - Moderate:** Border 1px solid `#D97706`, background `#FEF3C7`, text `#92400E`. Icon prefix: `▲ MOD`.
- **Risk Badge - Low:** Border 1px solid `#0D9488`, background `#CCFBF1`, text `#134E4A`. Icon prefix: `● LOW`.
- **Missing Telemetry Badge:** 45-degree diagonal hatched pattern background `#F1F5F9` with `#CBD5E1` lines, 1px dashed border `#94A3B8`, text `#475569`. Prefix: `? UNCOLLECTED`.

### 3. Patient Vitals Card (Dense Layout)
- Compact white card enclosed with 1px solid `#CBD5E1`.
- Header: 28px height, slate background `#F1F5F9`, title in `label-md` uppercase.
- Value Cluster: Number displayed in `data-metric` (`JetBrains Mono`, bold), immediately followed by unit (`label-sm`, `#475569`).
- Out-of-bounds indicators: Left-aligned 4px colored border stripe running vertically down the card (Teal for normal, Amber for elevated, Crimson for critical).

### 4. Input Fields
- Inset padding: `6px 10px` (`8px 12px` on touch devices).
- Border: 1px solid `#94A3B8`. Active/Focus: 2px solid `#0F766E` with zero blur glow.
- Default to `font-family: JetBrains Mono` whenever input type is numeric (e.g., systolic pressure, temperature, age).
- Multilingual input toggles automatically flip text direction to `rtl` and adjust font family when Urdu mode is selected.

### 5. Checkboxes & Radio Controls
- Minimum hit target: 44px outer touch area with a visible 18x18px bounding box.
- Checked state: `#0F766E` background with a 2px crisp white checkmark.
- Indeterminate / Incomplete State: Square fill in `#475569` for quick triage checklists.

### 6. Explainability Feature-Weight Bar (Interpretable CDSS)
- Visual horizontal bar showing positive or negative contribution to triage diagnosis.
- Base height: 8px.
- Positive risk contributor: `#991B1B`.
- Protective factor: `#0F766E`.
- Numeric value printed inline with `data-tabular` right alignment.