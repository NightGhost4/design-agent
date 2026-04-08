# design-agent

An autonomous visual design agent that generates professional UI components through a **visual feedback loop** — generate code, render it, screenshot it, critique the screenshot, and iterate until quality is earned, not assumed.

---

## The Problem

AI-generated frontends look vibe-coded because LLMs generate code **blind** — they never see what they built. They're trained on text descriptions of design, not visual experience. Their judgment is linguistic, not visual.

Three root causes:
1. No visual feedback loop — the agent never sees its own output
2. No art direction layer — LLMs jump straight to implementation with no creative brief, no POV, no mood
3. Default aesthetic mode — same fonts (Inter everywhere), same layout (centered max-w-7xl), same palette (gray + primary blue)

## The Solution

**Close the loop.** This agent sees what it builds.

```
Brief
  → Generate component (Claude Sonnet)
  → Render to browser (Playwright + Chromium)
  → Screenshot at 1440×900 and 390×844
  → Critique screenshot visually (Claude, 5 axes, 1–10)
  → Apply fixes with exact CSS/Tailwind values
  → Re-render → Re-critique → Repeat
  → Exit when overall score ≥ 8.0 (or max 7 iterations)
```

**Division of labor:**
- **Figma** → art layer: complex layered graphics, background compositions, visual identity, textures. Human-created or curated, exported as assets.
- **Code agent** → structural excellence: typography systems, navigation personality, layout rhythm, spacing intentionality
- **Critique loop** → evaluates structural work against visual references and design standards

---

## Current Status

All 4 tests passing end-to-end on Hetzner VPS (Helsinki, Ubuntu 24.04) as of April 2026.

| Test | What it validates |
|------|------------------|
| `test_a_screenshot.py` | Playwright + Chromium renders and screenshots HTML |
| `test_b_vision.py` | Claude vision API receives and critiques a screenshot |
| `test_c_generate.py` | Claude generates component code that renders correctly |
| `test_d_full_loop.py` | Full loop: generate → screenshot → critique → refine × 3 |

---

## Quick Local Setup

**Prerequisites:** Python 3.11+, an Anthropic API key.

```bash
git clone https://github.com/Agent-Integrator-team/design-agent.git
cd design-agent

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install anthropic playwright python-dotenv

playwright install chromium

cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY

bash run_tests.sh
```

That's it. The full loop runs locally in ~2 minutes. Cost: ~$0.25–0.50 in API credits for the full suite.

> **VPS setup** (for 24/7 autonomous operation) is a separate concern — see [`docs/vps-setup.md`](docs/vps-setup.md). Contributors don't need it.

---

## Repo Structure

```
design-agent/
├── README.md
├── .env.example                         # Required keys, no secrets
├── run_tests.sh                         # Run all 4 tests in sequence
│
├── tests/                               # Proof-of-concept test framework (all passing)
│   ├── test_a_screenshot.py             # Playwright pipeline validation
│   ├── test_b_vision.py                 # Claude vision API validation
│   ├── test_c_generate.py               # Code generation → render validation
│   └── test_d_full_loop.py              # Full loop proof-of-concept
│
├── agent/                               # Production agent (in progress)
│
├── soul/                                # Design context and standards
│   ├── design-soul.md                   # Core design principles for this agent
│   └── design-context.template.md      # Per-project design context template
│
├── references/                          # Curated reference screenshots (the agent's "design eye")
│   ├── nav/
│   ├── hero/
│   ├── typography/
│   ├── layout/
│   └── color/
│
├── templates/                           # Structural code templates
│   ├── nav/                             # NAV-01 (Floating), NAV-02 (Editorial), NAV-03 (Sidebar)
│   ├── hero/
│   ├── typography/
│   └── layout/
│
└── docs/
    ├── vps-setup.md                     # Hetzner VPS provisioning + deployment
    ├── local-setup.md                   # Extended setup notes
    └── adding-references.md            # How to curate reference screenshots
```

---

## How to Contribute

There are three ways to improve this agent's design output quality. All of them matter more than code changes.

### 1. Add reference screenshots

The agent critiques designs against reference images. More references = better judgment.

```
references/
├── nav/          → top-tier navigation implementations (Stripe, Linear, Vercel, etc.)
├── hero/         → hero sections worth aspiring to
├── typography/   → exceptional type hierarchy in practice
├── layout/       → intentional whitespace and grid work
└── color/        → professional palette applications
```

See [`docs/adding-references.md`](docs/adding-references.md) for sourcing guidelines. Quality over quantity — every image in `references/` shapes the agent's taste.

### 2. Improve soul.md

`soul/design-soul.md` contains the design principles and standards the agent critiques against. It's what "8/10" means. Currently the critique loop runs without strong anchoring — this is the highest-leverage thing to improve.

Good additions to soul.md:
- Specific anti-patterns with examples ("Inter 400 as body = automatic -1")
- Reference sites the agent should aspire toward
- Non-negotiables per component type

### 3. Build templates

`templates/` contains structural starting points that skip generic defaults. Three navigation templates are defined (see `templates/nav/`). Hero layouts, typography systems, and layout structures are next.

Templates encode design decisions that the critique loop then validates against, not just generates from scratch.

---

## Architecture

```
Brief + DESIGN.md
      │
      ▼
┌─────────────────┐
│  Generate       │  Claude Sonnet — writes React/Tailwind component
│  (code blind)   │  Uses: soul.md + template + brief
└────────┬────────┘
         │ component code
         ▼
┌─────────────────┐
│  Render         │  Playwright + Chromium
│                 │  1440×900 desktop + 390×844 mobile
└────────┬────────┘
         │ PNG screenshots
         ▼
┌─────────────────┐
│  Critique       │  Claude with vision — scores 5 axes 1–10
│                 │  Typography / Color / Layout / Polish / Professional Feel
│                 │  Returns JSON: scores + specific fixes with exact CSS values
└────────┬────────┘
         │
    overall ≥ 8.0? ──yes──► output final code
         │ no
         ▼
┌─────────────────┐
│  Refine         │  Claude applies fixes, constrained to not regress good axes
│                 │  Max 7 iterations, reverts if score drops
└────────┬────────┘
         │ updated code
         └──────────────► [back to Render]
```

**Model allocation:** Haiku for generation and refinement (cheap, adequate for code output). Sonnet for critique only (needs stronger visual judgment). Switch Sonnet → Opus for critique if quality ceiling is being hit — the switch point is `critique_screenshot()` in `tests/test_d_full_loop.py`.

**Quality threshold:** 8.0/10 overall. Configurable: 7.0 for internal tooling, 8.0 standard, 8.5 for client-facing premium work.

**Cost:** ~$0.35–0.55 per component through the full critique loop (4 iterations average). Haiku for generate/refine cuts the previous all-Sonnet estimate (~$0.70–1.00) roughly in half.

---

## How Deep Research Changed This Pipeline

In April 2026 we did an audit of the full ecosystem of tools doing similar work. Key findings that are changing how we build:

### What we're adding immediately

**Impeccable + Taste-Skill (global Claude Code skills)**
Both install as SKILL.md files that Claude Code auto-detects. They shape every generation request before code is written — banning Inter-everywhere defaults, prescribing aesthetic registers (soft premium, editorial, minimalist), enforcing typography contrast. Zero infrastructure change, highest leverage per hour of effort.
- Install: `npx skills add impeccable` and `npx skills add taste-skill`

**DESIGN.md loading (anchors the critique loop)**
The current critique loop has no reference point — scores are internally consistent but not grounded in anything real. The fix: load a `DESIGN.md` (target aesthetic spec) before the critique step. The [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) library has 58+ DESIGN.md files for Linear, Stripe, Vercel, Notion, etc. Per-project, you drop the relevant one in and the agent now knows what "8/10" looks like for that specific context. This is the single highest-impact change to output quality.

**Dembrandt (client token extraction)**
When a client says "match our existing site" — run `dembrandt` against their URL. It auto-extracts the full token set (colors, typography, spacing, shadows) in seconds and outputs structured JSON that feeds directly into DESIGN.md generation. Replaces hours of manual token documentation.

### What we're evaluating

**Stitch SDK (Google)** — An API-first headless generation engine with `project.generate()`, `screen.edit()`, `screen.variants()`, and built-in screenshot output. Our existing Python loop is proven and faster to iterate on, but Stitch's variant generation (multiple design directions from one prompt, scored and compared) is something our loop doesn't do yet. Evaluating as a parallel generation path.

**Pi Annotate (critique upgrade)** — Currently our critique produces text-based fix instructions. Pi Annotate's "Etch mode" captures exact CSS property diffs from DevTools (before/after with precise values) and feeds them to the agent as surgical edit instructions rather than descriptions. More precise iteration, fewer rounds to convergence.

**Figma Context MCP** — Makes the Figma art layer integration real. Currently Figma assets are manually exported and dropped in. This MCP reads Figma files and feeds design tokens, colors, and layout data to the code agent automatically.

### What stays the same

- Python + Playwright + Anthropic API core loop — proven, working, staying
- 5-axis critique scoring with JSON output — working well
- 8.0/10 quality threshold — calibrated from test runs, keeping it
- Haiku for generation steps, Sonnet/Opus for critique — cost model validated

---

## Environment Variables

```bash
# .env.example
ANTHROPIC_API_KEY=          # Required — get from console.anthropic.com
FIGMA_API_KEY=              # Optional — for Figma MCP integration
PEXELS_API_KEY=             # Optional — for stock asset integration
GITHUB_PAT=                 # Optional — for autonomous PR creation (VPS only)
```

---

## Notes

- `run_tests.sh` includes manual checkpoints — it pauses and asks you to visually verify screenshots before proceeding. This is intentional. The agent is only as good as a human's ability to sanity-check its output.
- Model ID: use `claude-sonnet-4-6` (not `claude-sonnet-4-6-20250514` — that ID doesn't exist in the API).
- The test framework writes to `tests/full_loop/` — gitignored. Don't commit generated output.
