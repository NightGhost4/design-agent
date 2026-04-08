# VPS Setup — 24/7 Autonomous Operation

This covers deploying the design agent to the Hetzner VPS for continuous background operation. **Contributors don't need this** — the local setup in the main README is sufficient for development.

---

## Infrastructure

| | |
|--|--|
| **Provider** | Hetzner Cloud |
| **Server** | CX23 — 2 vCPU, 4GB RAM, Helsinki (claude-vision #125913398) |
| **OS** | Ubuntu 24.04 |
| **IP** | 204.168.224.158 |
| **SSH** | `ssh root@204.168.224.158 -i C:\Users\norxl\.ssh\hetzner_vps` |
| **Cursor Remote SSH** | Host `claude-vision` in `~/.ssh/config` |

**Deploy user:** All agent operations run as `deploy` (non-root). Never run agents as root.

---

## Connect

```bash
# From Windows Terminal
ssh root@204.168.224.158 -i C:\Users\norxl\.ssh\hetzner_vps

# Switch to deploy user
su - deploy

# Project root
cd ~/agents/
```

---

## Project Structure on VPS

```
/home/deploy/agents/
├── .env                          # Shared API keys (chmod 600, never commit)
├── design-agent/                 # This repo, cloned here
│   ├── tests/
│   ├── soul/
│   ├── references/
│   └── ...
├── research-agent/               # Separate agent
├── coding-agent/                 # Separate agent
├── shared/
│   ├── notify.py                 # ntfy.sh push notifications
│   └── logging_config.py
├── healthcheck.sh
└── daily-summary.sh
```

---

## Initial Provisioning (already complete)

Documented here for reference if re-provisioning is ever needed.

```bash
# As root — system setup
apt update && apt upgrade -y
apt install -y python3.12 python3.12-venv python3-pip nodejs npm git build-essential

# Swap (prevents OOM during Playwright + model calls)
fallocate -l 4G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

# Security
ufw allow OpenSSH
ufw enable
apt install -y fail2ban

# Deploy user
useradd -m -s /bin/bash deploy
usermod -aG sudo deploy

# Python symlink (some scripts expect `python` not `python3`)
ln -s /usr/bin/python3 /usr/bin/python
```

```bash
# As deploy user — Python environment
cd ~/agents
python3.12 -m venv venv
source venv/bin/activate
pip install anthropic playwright python-dotenv

# Playwright + Chromium + all OS dependencies
playwright install chromium
playwright install-deps chromium

# Additional deps that were missing (added manually during setup)
apt install -y libnss3 libatk-bridge2.0-0 libdrm2 libxcomposite1 \
  libxdamage1 libxrandr2 libgbm1 libpango-1.0-0 libasound2t64 \
  libatspi2.0-0 libcups2 libnspr4
```

---

## Environment Variables

The `.env` at `/home/deploy/agents/.env` is shared across all agents:

```bash
ANTHROPIC_API_KEY=sk-ant-...
FIGMA_API_KEY=figd_...
PEXELS_API_KEY=...
GITHUB_PAT=ghp_...          # Scopes: repo, read:org, workflow
NTFY_TOPIC=...              # Your secret ntfy.sh topic string
```

`chmod 600 /home/deploy/agents/.env` — never world-readable.

The `run_tests.sh` loads this automatically via `source`. Python files load it via:
```python
from dotenv import load_dotenv
load_dotenv("/home/deploy/agents/.env")
```

---

## Deploying Updates

The deployment model is: push to GitHub → pull on VPS.

```bash
# On VPS as deploy user
cd ~/agents/design-agent
git pull origin main

# Activate venv if needed
source ~/agents/venv/bin/activate
```

No restart needed for the test framework. If/when a persistent daemon is running, use `systemctl restart design-agent`.

---

## Running Tests on VPS

```bash
ssh root@204.168.224.158 -i C:\Users\norxl\.ssh\hetzner_vps
su - deploy
cd ~/agents/design-agent
source ~/agents/venv/bin/activate
bash run_tests.sh
```

All 4 tests should pass. If Playwright fails, the most common fix is missing OS deps — re-run `playwright install-deps chromium`.

---

## Known Issues and Fixes

| Issue | Fix |
|-------|-----|
| `python: command not found` | `ln -s /usr/bin/python3 /usr/bin/python` (as root) |
| Playwright launch fails | `playwright install-deps chromium` + manually install `libnspr4 libasound2t64` |
| `export default function Component` causes render error | Strip with: `code.replace("export default function Component", "function Component")` |
| Model ID 404 | Use `claude-sonnet-4-6` not `claude-sonnet-4-6-20250514` |
| `.env` not loading in Python | Add `from dotenv import load_dotenv` + `load_dotenv("/home/deploy/agents/.env")` explicitly |

---

## Cost Reference

| Item | Monthly |
|------|---------|
| Hetzner CX23 | ~$5 |
| Anthropic API (medium usage) | $80–150 |
| Design agent API (additional) | $45–150 |
| Brave Search | $0–5 |
| **Total** | **~$135–315** |

Cost optimization lever: use Haiku for generation steps, Sonnet only for critiques.

---

## Next: Process Management

When the production agent (not just the test suite) is running continuously, use systemd:

```bash
# /etc/systemd/system/design-agent.service
[Unit]
Description=Design Agent
After=network.target

[Service]
User=deploy
WorkingDirectory=/home/deploy/agents/design-agent
ExecStart=/home/deploy/agents/venv/bin/python agent/main.py
Restart=always
RestartSec=10
EnvironmentFile=/home/deploy/agents/.env

[Install]
WantedBy=multi-user.target
```

```bash
systemctl enable design-agent
systemctl start design-agent
journalctl -u design-agent -f    # follow logs
```
