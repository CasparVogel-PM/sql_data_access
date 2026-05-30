# Frontend Design Guidelines

## Design Philosophy

Calm, grounded, and human. The interface should feel like a well-organised workspace — warm, approachable, and easy to scan at a glance. No flashy animations, no dark-mode tech aesthetics. Everything serves clarity.

---

## Color Palette

### Backgrounds
| Role | Color | Hex |
|---|---|---|
| Page background | Warm parchment | `#F5F0E8` |
| Card / panel | Off-white | `#FDFAF5` |
| Subtle section | Soft sand | `#EDE7D9` |

### Accents
| Role | Color | Hex |
|---|---|---|
| Primary action | Terracotta | `#C0714F` |
| Secondary accent | Sage green | `#7A9E7E` |
| Highlight / tag | Dusty rose | `#D4A5A5` |
| Warning | Muted ochre | `#C9A84C` |

### Text
| Role | Color | Hex |
|---|---|---|
| Body text | Dark brown | `#3B2F2F` |
| Secondary / labels | Warm grey | `#7A6F6F` |
| Disabled | Light taupe | `#B0A8A0` |

### Status colors (for campaign values)
| Status | Color | Hex |
|---|---|---|
| Draft | Taupe | `#A89880` |
| Ready | Sage | `#7A9E7E` |
| In approval | Dusty blue | `#7A9BB5` |
| Approved | Warm green | `#5A8A5A` |
| Locked | Terracotta | `#C0714F` |

---

## Typography

### Font choices
- **Headings:** `Lora` or `Georgia` — a warm serif that reads well at large sizes
- **Body / UI:** `Inter` or `Source Sans 3` — clean, highly legible at small sizes
- **Monospace (IDs, values):** `JetBrains Mono` or `Courier New` — only where needed

### Scale
| Element | Size | Weight | Line height |
|---|---|---|---|
| Page heading | 24px | 600 | 1.3 |
| Section heading | 18px | 600 | 1.4 |
| Body | 15px | 400 | 1.6 |
| Label / caption | 13px | 400 | 1.5 |
| Small / metadata | 12px | 400 | 1.4 |

### Readability rules
- Minimum contrast ratio: **4.5:1** for body text, 3:1 for large headings
- Never use font weights below 400 for body content
- Maximum line length: **70 characters** for reading-heavy areas
- Avoid italic for anything longer than a short label

---

## Layout

- Use generous whitespace — padding `24px` inside cards, `32px` between sections
- Align to a simple **8px grid**
- Keep pages **single-column or two-column** — no complex multi-column grids
- Cards have a subtle border (`1px solid #DDD5C8`) and soft shadow (`0 1px 4px rgba(0,0,0,0.06)`) — no harsh outlines
- Border radius: `8px` for cards and panels, `6px` for buttons, `4px` for inputs

---

## Components

### Buttons
- Primary: terracotta fill, white text, no shadow
- Secondary: transparent with terracotta border and text
- Destructive: muted red-brown (`#A04040`), used sparingly
- No gradient fills, no glow effects

### Inputs
- Background: white with a warm `#D5CFC8` border
- Focus state: border changes to terracotta, no glow ring
- Placeholder text in taupe (`#B0A8A0`)

### Tables & lists
- Row separator: `1px solid #EDE7D9` — light, not distracting
- Hover state: background shifts to `#F0EBE3`
- No zebra striping

### Status badges
- Small rounded pill, filled with a low-saturation version of the status color
- Text in the matching dark shade, not white

---

## What to avoid

- Gradients, glassmorphism, or neon accents
- Dark backgrounds (no dark mode by default)
- Animations beyond simple fade / 150ms transitions
- Icon-heavy layouts — use text labels alongside icons
- All-caps headings (hard to read at length)
- Thin `font-weight: 300` for any meaningful text
