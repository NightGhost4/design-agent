#!/bin/bash
# Run all design agent tests in order.
# Each test validates a link in the chain.
# Stop on first failure.

set -e

# Load .env from agents root if it exists
ENV_FILE="$(dirname "$0")/../.env"
if [ -f "$ENV_FILE" ]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

echo "============================================"
echo "DESIGN AGENT FRAMEWORK — TEST SUITE"
echo "============================================"
echo ""

echo "[TEST A] Screenshot pipeline (Playwright + Chromium)"
echo "────────────────────────────────────────────"
python tests/test_a_screenshot.py
echo ""
read -p "Check tests/test_a_desktop.png — does it look correct? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then echo "Fix Playwright before continuing."; exit 1; fi

echo ""
echo "[TEST B] Vision API (Claude critiques a screenshot)"
echo "────────────────────────────────────────────"
python tests/test_b_vision.py
echo ""
read -p "Did Claude return a reasonable critique? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then echo "Fix API key / vision access."; exit 1; fi

echo ""
echo "[TEST C] Generation → Render (Claude writes code, Playwright renders it)"
echo "────────────────────────────────────────────"
python tests/test_c_generate.py
echo ""
read -p "Check tests/test_c_output.png — did it render a real component? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then echo "Fix code generation prompts."; exit 1; fi

echo ""
echo "[TEST D] FULL LOOP (generate → screenshot → critique → refine × 3)"
echo "────────────────────────────────────────────"
python tests/test_d_full_loop.py

echo ""
echo "============================================"
echo "ALL TESTS COMPLETE"
echo "============================================"
echo ""
echo "If the scores improved across iterations and the"
echo "screenshots visibly got better, the framework works."
echo "You're ready to build the full agent."
