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
  → Screenshot at 1440×900 (desktop)
  → Critique screenshot visually (Claude, 5 axes, 1–10)
  → Apply fixes with exact CSS/Tailwind values
  → Re-render → Re-critique → Repeat
  → Exit when overall score ≥ 8.0 (or max 7 iterations)
```

**Division of labor:**
- **Figma** → art layer: complex layered graphics, background compositions, visual identity, textures. Human-created or curated, exported as assets.
- **Code agent** → structural excellence: typography systems, navigation personality, layout rhythm, spacing intentionality
- **Critique loop** → evaluates structural work against design standards (visual references planned)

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
git clone https://github.com/your-username/design-agent-test.git
cd design-agent-test

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt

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
design-agent-test/
├── README.md
├── requirements.txt                     # anthropic, playwright, python-dotenv
├── .env.example                         # Required keys, no secrets
├── run.py                               # CLI entry point — runs a full design loop
├── run_tests.sh                         # Run all 4 stage tests in sequence
│
├── agent/                               # Core package
│   ├── __init__.py                      # Public API: run_loop, AgentConfig, CritiqueResult
│   ├── config.py                        # AgentConfig dataclass + configure_logging
│   ├── generator.py                     # generate_component()
│   ├── renderer.py                      # render_and_screenshot()
│   ├── critic.py                        # critique_screenshot() + CritiqueResult dataclass
│   ├── refiner.py                       # refine_component()
│   ├── loop.py                          # run_loop() + LoopResult dataclass
│   └── utils.py                         # extract_json_from_text, strip_code_fences, with_retry
│
├── tests/                               # Integration tests — validate each pipeline stage
│   ├── test_a_screenshot.py             # Playwright + Chromium renders and screenshots HTML
│   ├── test_b_vision.py                 # Claude vision API receives and critiques a screenshot
│   ├── test_c_generate.py               # Claude generates component code that renders correctly
│   └── test_d_full_loop.py              # Full loop: generate → screenshot → critique → refine × 3
│
├── soul/                                # Design standards and context
│   ├── design-soul.md                   # Core design principles (5 critique axes)
│   └── design-context.template.md      # Per-project design context template
│
└── docs/
    └── vps-setup.md                     # Hetzner VPS provisioning + deployment
```

---

## How to Contribute

There are three ways to improve this agent's design output quality. All of them matter more than code changes.

### 1. Add reference screenshots *(planned)*

The architecture is designed to pass reference images into the critique step alongside the screenshot — giving the model a visual target, not just scoring criteria. The `references/` directory structure is defined but the critic prompt doesn't yet include them.

```
references/
├── nav/          → top-tier navigation implementations (Stripe, Linear, Vercel, etc.)
├── hero/         → hero sections worth aspiring to
├── typography/   → exceptional type hierarchy in practice
├── layout/       → intentional whitespace and grid work
└── color/        → professional palette applications
```

Quality over quantity — every image added here will shape the agent's taste once wired in.

### 2. Improve soul.md

`soul/design-soul.md` contains the design principles and standards the agent critiques against — it's what "8/10" means. The critic loads this file automatically at startup and includes it in every critique prompt, anchoring scores to real standards rather than the model's defaults.

Good additions to soul.md:
- Specific anti-patterns with examples ("Inter 400 as body = automatic -1")
- Reference sites the agent should aspire toward
- Non-negotiables per component type

### 3. Build templates *(planned)*

`templates/` will contain structural starting points that skip generic defaults — three navigation templates are designed (NAV-01 Floating, NAV-02 Editorial, NAV-03 Sidebar, defined in `soul/design-soul.md`), but the code scaffolding is not yet built. Templates encode design decisions that the critique loop validates against, rather than generating from scratch each time.

---

## Architecture

```
Brief
      │
      ▼
┌─────────────────┐
│  Generate       │  Claude Haiku — writes React/Tailwind component
│  (code blind)   │  Uses: brief
└────────┬────────┘
         │ component code
         ▼
┌─────────────────┐
│  Render         │  Playwright + Chromium
│                 │  1440×900 desktop
└────────┬────────┘
         │ PNG screenshots
         ▼
┌─────────────────┐
│  Critique       │  Claude Sonnet with vision — scores 5 axes 1–10
│                 │  Anchored to soul/design-soul.md standards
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

**Design context loading (anchors the critique loop)**
The critique loop is anchored to `soul/design-soul.md` — a baseline scoring standard that defines what each axis score means (typography hierarchy, color harmony, layout rhythm, polish, professional feel). The critic loads this file automatically at startup; scores are grounded in those standards, not the model's defaults.

For per-project context, drop a `design-context.md` in the working directory. `AgentConfig.context_path` defaults to that path and auto-loads if the file exists, overriding soul.md where they conflict. The [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) library has 58+ context files for Linear, Stripe, Vercel, Notion, etc. — pick the one that matches the project aesthetic and the agent will score against it.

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

---

## Known Limitations

- **Desktop only.** The critique loop renders and evaluates at 1440×900. Mobile breakpoints are generated but never visually validated — a component can score 8.0/10 on desktop with a broken mobile layout.
- **No reference images in critique.** The `references/` directory is designed for taste calibration but the critic prompt doesn't yet include them. Critique is anchored to `soul/design-soul.md` standards and the brief — not visual examples.
- **CDN dependencies.** The HTML template pulls Tailwind, React, Babel, and Google Fonts from external URLs. Screenshots are non-reproducible if those CDNs change or are unavailable (VPS/CI runner may have connectivity issues).
- **Max iterations caps improvement.** Some components need structural rethinking, not just CSS tweaks — the refine step can adjust styles but can't change the component's layout architecture.
- **No cost tracking.** Token usage per API call is available via the Anthropic SDK response, but there's no aggregation across a full run.

## Next Steps

- **Mobile in the loop** — render at 390×844 alongside desktop, pass both screenshots to critique, score mobile separately
- **Context-aware critique** — load `design-context.md` from the working directory if present; the agent then knows what "8/10" looks like for that specific project (see [`soul/design-context.template.md`](soul/design-context.template.md))
- **Batch mode** — accept a list of briefs and run loops in parallel, useful for generating multiple component variants
- **Run report** — write a markdown summary comparing v1 → final: side-by-side score tables, screenshot thumbnails, total token cost
