"""
Test D: Full design loop — generate → screenshot → critique → refine → repeat.
Validates that the feedback loop converges toward higher quality.

Run Tests A-C first to verify individual pieces work.
"""
import asyncio
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from agent import AgentConfig, configure_logging, run_loop

configure_logging()


async def main():
    config = AgentConfig(max_iterations=3)

    brief = (
        "Hero section for a modern medical content platform. "
        "Dark mode, calming blue-to-indigo gradient, bold 48px+ heading, "
        "one-line subtitle, single prominent CTA button, "
        "subtle decorative element (gradient orb or mesh). "
        "Should feel trustworthy, clean, and premium."
    )

    output_dir = Path("tests/full_loop")

    print("=" * 60)
    print("VISUAL DESIGN AGENT — FULL LOOP TEST")
    print(f"Brief: {brief[:80]}...")
    print(f"Max iterations: {config.max_iterations}")
    print("=" * 60)

    result = await run_loop(brief, config, output_dir=output_dir)

    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)
    print(f"Iterations run: {result.iterations_run}")
    print(f"Final score:    {result.final_critique.overall:.1f}/10")
    print(f"Threshold met:  {'yes' if result.reached_threshold else 'no'}")
    print(f"\nOutput dir: {output_dir.resolve()}")
    print("\nFiles generated:")
    for f in sorted(output_dir.iterdir()):
        print(f"  {f.name} ({f.stat().st_size:,} bytes)")

    print("""
WHAT TO CHECK:
  1. Open screenshot_v1.png — this is the first attempt
  2. Open critique_v1.json — see what Claude thought was wrong
  3. Open screenshot_v2.png — did the refinement improve it?
  4. Compare v1 → v2 → v3 side by side

  If the scores trend upward and the screenshots visibly improve,
  the feedback loop is working.
""")


asyncio.run(main())
