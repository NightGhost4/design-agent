"""Entry point — run a full design loop from the command line."""
import asyncio
from dotenv import load_dotenv
from agent import AgentConfig, configure_logging, run_loop

load_dotenv()
configure_logging()

BRIEF = (
    "Hero section for a modern medical content platform. "
    "Dark mode, calming blue-to-indigo gradient, bold 48px+ heading, "
    "one-line subtitle, single prominent CTA button, "
    "subtle decorative element (gradient orb or mesh). "
    "Should feel trustworthy, clean, and premium."
)

if __name__ == "__main__":
    result = asyncio.run(run_loop(BRIEF, AgentConfig(), output_dir="output"))
    print(f"\nDone — {result.iterations_run} iteration(s), final score {result.final_critique.overall:.1f}/10")
    print("Output saved to: output/")
