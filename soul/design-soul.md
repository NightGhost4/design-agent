# Design Soul

This document defines what "good" means for this agent. It anchors the critique loop to real standards so scores are grounded, not internally consistent but meaningless.

Every critique, every fix, every iteration should be measured against this.

---

## What We're Aiming For

Not impressive. Not flashy. **Considered.**

The target is work that a senior designer at Stripe, Linear, or Vercel would not be embarrassed to ship. That means:
- Every spacing decision is intentional, not default
- Typography creates hierarchy without fighting itself
- Color serves the content, not the other way around
- Nothing is there because it was easy to add

**Reference ceiling:** Stripe, Linear, Vercel, Resend, Clerk, Liveblocks, Raycast.
**What we're actively avoiding:** Anything that looks like it came from a Tailwind UI component copy-paste.

---

## The Five Critique Axes

### 1. Typography (1–10)

What we look for:
- Clear 3-level hierarchy (heading / subheading / body) with meaningful size contrast — not 18px vs 20px
- Font weight used as a design tool, not just bold vs. normal
- Letter-spacing applied intentionally: tight on large display text, slightly open on all-caps labels
- Line height calibrated per context: 1.1–1.2 for display, 1.5–1.7 for body
- Maximum 2 typefaces, and they should contrast (serif + sans, not two similar sans)

**Automatic deductions:**
- Inter 400 as the only typeface: −2
- No weight contrast between heading and body: −1
- Default Tailwind font sizes with no adjustment: −1
- Justified text: −1

**8/10 baseline:** A reader's eye should move naturally through the hierarchy without effort. If you have to search for the headline, it's below 7.

---

### 2. Color (1–10)

What we look for:
- 1 primary, 1 accent, rest neutrals — three-color maximum for most components
- Primary color has a clear purpose: it marks the thing you should do next
- Neutrals are warm or cool, not pure gray (pure `#808080` reads as undesigned)
- Dark mode: not just inverted — dark surfaces should be layered (950 / 900 / 800), not flat
- Background color is doing something: texture, gradient, or intentional restraint

**Automatic deductions:**
- Purple + pink gradient for no reason: −2 (the vibe-code signature)
- Pure black (`#000`) or pure white (`#fff`) as background: −1
- More than 3 distinct hues in a single component: −1
- Low contrast text (below WCAG AA): −2

**8/10 baseline:** The palette reads as a deliberate choice. A different palette would feel wrong for this content.

---

### 3. Layout (1–10)

What we look for:
- Whitespace is used intentionally — some sections breathe more than others for emphasis
- Asymmetry is a tool: not everything centered, not everything left-aligned
- Grid is visible but not mechanical — elements can break the grid when they earn it
- Mobile layout is a redesign, not a stack of the desktop layout
- Vertical rhythm: consistent spacing unit applied across all gaps

**Automatic deductions:**
- Everything `max-w-7xl mx-auto` with identical padding: −2
- No use of negative space as a design element: −1
- Mobile is just `flex-col` of desktop: −1
- Section padding identical across all sections: −1

**8/10 baseline:** Remove 30% of the content — the layout should still feel intentional, not just empty.

---

### 4. Polish (1–10)

What we look for:
- Hover states exist and are considered (not just `opacity-80`)
- Transitions are subtle and functional: 150–200ms, ease-out, on the right properties
- Focus states are visible and designed, not just the browser default
- Border radii are consistent: one system, not 4px here, 8px there, rounded-full somewhere else
- Icons are sized to the text they sit next to, not at a fixed arbitrary size

**Automatic deductions:**
- No hover states on interactive elements: −2
- `transition-all` (lazy): −1
- Mixed border radius system (e.g., `rounded` and `rounded-xl` in the same component): −1
- Default browser focus ring with no overrides: −1

**8/10 baseline:** The component behaves as well as it looks. Interaction reveals consideration, not an afterthought.

---

### 5. Professional Feel (1–10)

This is the holistic axis. It answers: does this look designed, or generated?

Signals that hurt this score:
- "AI purple" — the default gradient everyone gets
- Everything center-aligned with no reason
- Generic placeholder copy ("Welcome to Our Platform", "Discover More")
- Stock photo treatment: full-bleed hero image with white overlay text
- Shadows that don't make physical sense (light from multiple directions)
- Components that look like they belong to different design systems

Signals that help:
- Intentional constraint — something was left out deliberately
- Type is doing design work, not just communicating
- The component has a point of view
- It would look wrong in a different context (it belongs here)

**8/10 baseline:** Show this to a designer without context. They should say "who made this?" not "what generated this?"

---

## Non-Negotiables

These are hard stops. A design fails regardless of other scores if it has:

- Text contrast below WCAG AA (4.5:1 body, 3:1 large)
- `cursor: default` on buttons
- No mobile viewport consideration at all
- Placeholder text that includes the word "Lorem"
- Background image with white text and no contrast layer

---

## Navigation Templates

Three defined navigation personalities. When generating nav, pick one and commit:

**NAV-01: Minimal Floating**
Transparent background, frosted glass on scroll (`backdrop-blur`), generous padding (py-5+), serif or high-contrast sans type, max 4 nav items, one clear CTA. Feels like: Vercel, Resend, Clerk.

**NAV-02: Editorial Heavy**
Nav as a design statement. Large brand name (text-2xl+), scale contrast between brand and links, typographic active states (not just underline — try weight shift or color shift), links treated as content not utility. Feels like: design studios, editorial platforms.

**NAV-03: Sidebar**
Vertical rail, icon + label at rest, label-only on expand, color-block active state. Used for: dashboards, tools, apps. Never for marketing pages.

---

## Per-Project Override: design-context.md

This file defines the baseline for all components. Per-project design context lives in `design-context.md` (see `soul/design-context.template.md`). When a project file exists, its constraints override this file on any axis it specifies.

The hierarchy:
1. `design-context.md` (project-specific, highest authority)
2. `design-soul.md` (this file — baseline standards)
3. The critique model's prior training

If a project context says "brutalist, no shadows, flat color" — the critique loop evaluates against that, not against this file's "layered dark surfaces" guidance.

---

## Reference Sites (agent's design eye)

Use these as the mental benchmark when scoring:

| Category | Sites |
|----------|-------|
| Marketing / SaaS | Stripe, Linear, Vercel, Resend, Liveblocks |
| Dashboards | Raycast, Arc, Craft |
| Editorial / Agency | Basement Studio, Rauno, paco.me |
| E-commerce | Allbirds, Graza, Brightland |
| Developer tools | Clerk, Supabase, Planetscale |

When scoring "Professional Feel," mentally compare to the nearest relevant site in this list. Not "is this impressive" but "would this fit next to that."
