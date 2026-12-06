---
name: "CryptoGuard Design System"
description: "Futuristic dark-mode cybersecurity design system with deep navy surfaces, electric blue and violet accents, glassmorphic depth, and technical typography."
---

## Overview

CryptoGuard is a modern, enterprise-grade cybersecurity web application for AES-256-GCM text and multimedia encryption. The interface conveys cryptographic precision, zero-trust reliability, and futuristic sophistication without sacrificing everyday workspace clarity.

The aesthetic combines **Glassmorphism** (frosted translucent surfaces with subtle backdrop blur and hairline luminous borders) with **Technical Modernism** (strict 8px grid alignment, tabular monospace telemetry, and high-contrast typography). Deep navy and obsidian surfaces keep focus on the encryption workspace, while electric blue and violet accents signal active cryptographic states, primary actions, and 3D security visuals.

## Colors

CryptoGuard operates in a dedicated **dark theme** anchored by deep navy (`#11131B`) and obsidian (`#0C0E16`) surfaces, avoiding pure `#000000` to prevent text halation. Electric blue (`#2563EB` / `#B4C5FF`) drives primary interactive actions, while violet (`#7C3AED` / `#D2BBFF`) highlights secondary cryptographic workflows and 3D depth accents.

- **Primary (Electric Blue):** Core encryption actions, active navigation states, and primary CTAs.
- **Secondary (Violet Accent):** Multimedia/image workflows, 3D shield/lock highlights, and gradient accents.
- **Surfaces:** Layered deep navy tonal steps (`surface-container-lowest` through `surface-container-highest`) paired with translucent glassmorphic overlays.
- **Semantic Status:** Emerald (`success`) for verified encryption/decryption and integrity checks; Amber (`warning`) for weak keys or unverified inputs; Coral (`error`) for authentication tag mismatches or invalid keys.

```yaml
colors:
  electric-blue: "#2563EB"
  violet-accent: "#7C3AED"
  cyan-glow: "#38BDF8"
  success: "#34D399"
  on-success: "#022C22"
  warning: "#FBBF24"
  on-warning: "#451A03"
  light:
    primary: "#004AC6"
    on-primary: "#FFFFFF"
    primary-container: "#2563EB"
    on-primary-container: "#EEEFFF"
    secondary: "#712AE2"
    on-secondary: "#FFFFFF"
    secondary-container: "#8A4CFC"
    on-secondary-container: "#FFFBFF"
    tertiary: "#943700"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#BC4800"
    on-tertiary-container: "#FFEDE6"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#FAF8FF"
    on-background: "#191B23"
    surface: "#FAF8FF"
    surface-dim: "#D9D9E5"
    surface-bright: "#FAF8FF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F3F3FE"
    surface-container: "#EDEDF9"
    surface-container-high: "#E7E7F3"
    surface-container-highest: "#E1E2ED"
    on-surface: "#191B23"
    surface-variant: "#DFE1F4"
    on-surface-variant: "#434655"
    outline: "#737686"
    outline-variant: "#C3C6D7"
    inverse-surface: "#2E3039"
    inverse-on-surface: "#F0F0FB"
    inverse-primary: "#B4C5FF"
    shadow: "#000000"
    scrim: "#000000"
  dark:
    primary: "#B4C5FF"
    on-primary: "#002A78"
    primary-container: "#2563EB"
    on-primary-container: "#EEEFFF"
    secondary: "#D2BBFF"
    on-secondary: "#3F008E"
    secondary-container: "#6001D1"
    on-secondary-container: "#C9AEFF"
    tertiary: "#FFB596"
    on-tertiary: "#581E00"
    tertiary-container: "#BC4800"
    on-tertiary-container: "#FFEDE6"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#11131B"
    on-background: "#E1E2ED"
    surface: "#11131B"
    surface-dim: "#11131B"
    surface-bright: "#373942"
    surface-container-lowest: "#0C0E16"
    surface-container-low: "#191B23"
    surface-container: "#1D1F27"
    surface-container-high: "#282A32"
    surface-container-highest: "#32343D"
    on-surface: "#E1E2ED"
    surface-variant: "#434655"
    on-surface-variant: "#C3C6D7"
    outline: "#8D90A0"
    outline-variant: "#434655"
    inverse-surface: "#E1E2ED"
    inverse-on-surface: "#2E3039"
    inverse-primary: "#0053DB"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

CryptoGuard pairs **Schibsted Grotesk** for sharp, authoritative headlines with **Commissioner** for clean, legible body copy and **Spline Sans Mono** for cryptographic hashes, IVs, key fingerprints, and ciphertext readouts. Every display and headline level above `32px` defines a `-mobile` counterpart.

Icons: Lucide

```yaml
typography:
  display-lg:
    fontFamily: "Schibsted Grotesk"
    fontSize: 56px
    fontWeight: 700
    lineHeight: 62px
    letterSpacing: -1.2px
  display-lg-mobile:
    fontFamily: "Schibsted Grotesk"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.6px
  display-md:
    fontFamily: "Schibsted Grotesk"
    fontSize: 40px
    fontWeight: 700
    lineHeight: 46px
    letterSpacing: -0.8px
  display-md-mobile:
    fontFamily: "Schibsted Grotesk"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.4px
  headline-lg:
    fontFamily: "Schibsted Grotesk"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.5px
  headline-md:
    fontFamily: "Schibsted Grotesk"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.3px
  headline-sm:
    fontFamily: "Schibsted Grotesk"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Commissioner"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Commissioner"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Commissioner"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Commissioner"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Commissioner"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Commissioner"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.2px
  label-md:
    fontFamily: "Commissioner"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.4px
  label-sm:
    fontFamily: "Commissioner"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.5px
  mono-md:
    fontFamily: "Spline Sans Mono"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

The application uses a **12-column responsive grid** on desktop (`max-w-7xl` / `1280px` container for marketing and `100%` fluid workspace with a `260px` persistent sidebar for the app shell), collapsing to 4 columns on mobile (`390px`) with a slide-over navigation drawer. All spacing adheres strictly to a **4px/8px base unit**.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 64px
  page-margin: 24px
```

## Elevation & Depth

Depth is established through **tonal surface layering** combined with **translucent glassmorphism** (`backdrop-blur-xl` over semi-transparent navy containers) and **luminous hairline borders** (`outline-variant` at subtle opacity, or soft electric-blue/violet glow on active cryptographic cards and primary CTAs). Avoid heavy opaque drop shadows; rely on subtle ambient blue/violet edge illumination to separate interactive panels from the deep navy canvas.

## Shapes

CryptoGuard uses crisp, modern rounded corners that feel engineered rather than bubbly. Interactive controls use `8px`–`12px` radii, glassmorphic workspace cards use `16px` (`lg`), hero showcase containers use `24px` (`xl`), and status pills use `9999px` (`full`).

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Motion is fluid, deliberate, and hardware-accelerated (`transform` and `opacity` only). Interactive feedback on buttons and toggles lands within `150ms`. Page and mode transitions (such as switching between plaintext and ciphertext or initiating a file scan) decelerate smoothly over `300ms`. Ambient 3D security visuals and subtle particle fields move continuously at low velocity and respect `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-enter:
    duration: 300ms
    delay: 0ms
    timingFunction: cubic-bezier(0.16, 1, 0.3, 1)
  surface-exit:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
  scan-pulse:
    duration: 1800ms
    delay: 0ms
    timingFunction: ease-in-out
```

## Voice & Content Strategy

- **Tone of voice:** Authoritative, transparent, and reassuring. Use precise cryptographic terms (`AES-256-GCM`, `128-bit Auth Tag`, `PBKDF2-SHA256`, `96-bit IV`) explained in plain, scannable language. Avoid hype or vague buzzwords.
- **Capitalisation:** Sentence case for headings, body copy, and navigation labels; uppercase `tracking-wider` only for micro-badges (`AES-256-GCM`, `VERIFIED`).
- **Terminology:** Consistently use *Plaintext*, *Ciphertext*, *Passphrase*, *Encrypt*, and *Decrypt*.
- **Button labels:** Action-oriented verb phrases naming the outcome (`Encrypt Text`, `Decrypt Image`, `Copy Ciphertext`, `Download Encrypted File`).
- **Numbers & telemetry:** All byte counts, latencies, entropy bits, and timestamps use `tabular-nums` in `Spline Sans Mono`.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
