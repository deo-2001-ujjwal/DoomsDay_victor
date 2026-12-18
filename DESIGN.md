# TITAN AI — Design System & UI/UX Specification

## 1. Visual Identity
TITAN AI combines aerospace/superhero command-center precision with enterprise industrial clarity. Two switchable themes are implemented via CSS custom properties in `frontend/src/index.css` and persisted in `localStorage` via `useAppStore` (`frontend/src/stores/appStore.ts`).

### Theme 1 — STARK MODE (`[data-theme="stark"]`)
- **Primary Background:** `#070709`
- **Secondary Background:** `#100d10`
- **Panel Background:** `#171216`
- **Primary Red:** `#e1062c`
- **Energy Red:** `#ff304f`
- **Metallic Gold:** `#d4a853`
- **Reactor Cyan:** `#51e5ff`
- **Core Geometry:** Circular concentric arc-reactor rings.

### Theme 2 — DOOM MODE (`[data-theme="doom"]`)
- **Primary Background:** `#040907`
- **Secondary Background:** `#07120e`
- **Panel Background:** `#0d1b15`
- **Primary Emerald:** `#00c878`
- **Energy Green:** `#39ff88`
- **Metallic Silver:** `#aab7b3`
- **Mystic Energy:** `#9affce`
- **Core Geometry:** Hexagonal geometric energy frame with rotating outer rings.

## 2. Semantic Status Colors (Theme-Invariant)
Implemented in `frontend/src/components/StatusBadge.tsx`. These never change meaning when switching between Stark and Doom modes:
- **Healthy:** `#10B981` + `CheckCircle2` icon
- **Warning:** `#F59E0B` + `AlertTriangle` icon
- **Critical:** `#EF4444` + `XOctagon` icon
- **Offline:** `#9CA3AF` + `PowerOff` icon
- **Under Maintenance:** `#3B82F6` + `Wrench` icon
- **Insufficient Data:** `#A855F7` + `HelpCircle` icon

## 3. Typography
Loaded in `frontend/index.html`:
- **Headings / HUD:** `Space Grotesk` and `Orbitron` (`.font-display`, `.font-orbitron`)
- **Body:** `Inter`
- **Metrics / Machine IDs:** `JetBrains Mono` (`.font-mono-tech`)

## 4. Signature Components
- **Emblem (`TitanEmblem.tsx`):** Geometric `T` inside dashed energy ring with radial circuit ticks.
- **Central Intelligence Core (`IntelligenceCore.tsx`):** SVG arc gauge displaying Fleet Health %, surrounded by Availability, Warnings, Critical Assets, Coverage, and Compliance.
- **Equipment SVGs (`MachineSvg.tsx`):** Custom vector schematics for CNC, Pump, Compressor, Conveyor, and Motor/General assets.
- **Startup Sequence (`StartupSequence.tsx`):** 2.2-second boot overlay probing `/api/health`, with a **Skip Intro** button and `prefers-reduced-motion` bypass.
- **Command Palette (`CommandPalette.tsx`):** `Ctrl+K` quick jump to all 18 routes or any `M-XXX` machine detail page.
