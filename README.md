# Mailchimp Auto-Automation Agent

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Playwright](https://img.shields.io/badge/browser-Playwright-orange.svg)](https://playwright.dev/)

**Automated end-to-end UX audit agent for Mailchimp Customer Journey Builder (CJB).** Builds automation flows as real personas, screenshots every step, documents usability issues to structured JSONL, and publishes HTML reports.

---

## Architecture

```mermaid
flowchart LR
    BQ["BigQuery\nFlow Recipes"] --> Agent
    Personas["Persona\nPlaybooks"] --> Agent
    Agent["Auto-Automation\nAgent"] -->|browser automation| MC["Mailchimp CJB\n(Draft only)"]
    MC -->|every step| SS["Screenshots"]
    MC -->|pass/fail/blocked| JSONL["JSONL Findings"]
    JSONL --> Report["HTML Report"]
    Report --> GHP["GitHub Pages"]
    SS --> Report
```

## Purpose & Goals

Mailchimp's Customer Journey Builder is the primary automation surface for 14M+ accounts. This agent exists to:

1. **Systematically audit CJB UX** — by building real automation flows through the live UI as different customer personas (e-commerce SMB, professional services)
2. **Capture every friction point** — screenshots, timing, barriers, bugs, and confusing UI patterns logged to a structured JSONL schema with the 8-stage CJB workflow taxonomy
3. **Generate actionable reports** — HTML reports with deduped issue cards, severity ratings (P0–P3), HVC theme mapping, and fix proposals tied to engineering lanes
4. **Enable repeatable regression testing** — run the same persona flows after product changes to measure improvement
5. **Bridge product and engineering** — findings map directly to HVC (high-value customer) themes and MRR exposure estimates

## How It Works

The agent runs a loop for each persona:

1. **Authenticate** — log into Mailchimp (handles Intuit SSO, cookie banners, 2FA pause)
2. **Navigate** — reach the Customer Journey Builder
3. **Execute playbook** — step through the persona's flow recipe (create journey, set trigger, add emails, configure delays, review)
4. **Log findings** — at each step, record pass/fail/blocked with evidence to JSONL
5. **Capture screenshots** — P0/P1 issues get full-page screenshots; P2/P3 get snapshots
6. **Synthesize** — deduplicate findings, map to known HVC themes, generate HTML report and fix backlog

**Safety invariant:** The agent NEVER activates flows. All journeys are saved as Draft with test-only audiences.

## Components

| Module | Description |
|--------|-------------|
| `agent/config.py` | Configuration from `.env` and environment variables |
| `agent/browser.py` | Browser abstraction — Playwright and Cursor Browser MCP backends |
| `agent/flow_builder.py` | CJB flow building orchestrator with built-in e-commerce and ProServ recipes |
| `agent/screenshot.py` | Screenshot capture with severity-based filtering |
| `agent/findings.py` | JSONL logger with schema validation and dedup |
| `agent/report_builder.py` | HTML report generator with KPI dashboard, stage summary, and issue cards |
| `agent/bigquery_client.py` | BigQuery integration for sourcing flow recipes |

## Prerequisites

- **Python 3.11+**
- **Playwright** — `pip install playwright && playwright install chromium`
- **Mailchimp account** — with CJB access (Standard plan or higher)
- **Cursor IDE** (optional) — for running via the Cursor skill with browser MCP
- **BigQuery access** (optional) — for sourcing flow recipes from a data warehouse
- **GitHub CLI** (optional) — for publishing reports to GitHub Pages

## Setup

```bash
# Clone the repo
git clone https://github.com/deepakp1308/mailchimp-auto-automation-agent.git
cd mailchimp-auto-automation-agent

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Configure credentials
cp .env.example .env
# Edit .env with your Mailchimp credentials
```

Create a `.env` file:

```env
MC_EMAIL=your-email@example.com
MC_PASSWORD=your-password
MC_ACCOUNT_LABEL=my-account

# Optional: BigQuery
BQ_PROJECT=your-gcp-project
BQ_DATASET=your-dataset
BQ_TABLE=flow_recipes

# Optional: Browser settings
BROWSER_BACKEND=playwright
HEADLESS=true
```

## Usage

### CLI

```bash
# Full audit — both personas
python3 scripts/run_audit.py

# Single persona
python3 scripts/run_audit.py --persona ecom
python3 scripts/run_audit.py --persona proserv

# Headed mode (watch the browser)
python3 scripts/run_audit.py --headed

# Use BigQuery recipes
python3 scripts/run_audit.py --use-bigquery

# Build report from existing findings
python3 scripts/build_report.py

# Generate fix backlog
python3 scripts/synthesize_backlog.py

# Seed sample data for testing
python3 scripts/seed_findings.py
```

### Cursor Skill

In Cursor IDE, invoke the skill:

> "Run auto-automation agent" or "CJB audit"

The agent will use the browser MCP to automate Mailchimp in the Cursor-managed browser. See `.cursor/skills/auto-automation/SKILL.md` for the full runbook.

### Programmatic

```python
from agent.browser import create_browser
from agent.config import AgentConfig
from agent.findings import FindingsLogger
from agent.flow_builder import FlowBuilder, BUILTIN_RECIPES

config = AgentConfig.from_env(Path(".env"))
browser = create_browser(config)
logger = FindingsLogger(config)

browser.launch()
builder = FlowBuilder(browser, config, logger)
builder.run_full_audit([BUILTIN_RECIPES["ecom"]])
browser.close()
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MC_EMAIL` | — | Mailchimp login email (required) |
| `MC_PASSWORD` | — | Mailchimp password (required) |
| `MC_ACCOUNT_LABEL` | `default` | Label for reports |
| `BROWSER_BACKEND` | `playwright` | `playwright` or `mcp` |
| `HEADLESS` | `true` | Run browser headless |
| `BQ_PROJECT` | — | Google Cloud project for BigQuery |
| `BQ_DATASET` | — | BigQuery dataset |
| `BQ_TABLE` | — | BigQuery table with flow recipes |

## Safety & Guardrails

These rules are enforced in code and in the Cursor guardrail rule (`.cursor/rules/agent-guardrails.mdc`):

- **Draft only** — the agent never clicks "Turn on" or activates any flow
- **Test audience only** — uses `Scrawler QA` list with <5 test contacts
- **Naming convention** — all journeys, lists, and tags prefixed with `Scrawler_`
- **Credentials from env only** — never hardcoded, never committed, never in reports
- **2FA handoff** — pauses and asks the user to complete 2FA manually
- **Stop conditions** — auto-stops on: login fails 2x, step deadlocks 3x, unexpected "live" status

## Findings Schema

Each JSONL line follows `schemas/findings-schema.json`:

```json
{
  "run_id": "2025-01-15",
  "persona": "ecom",
  "step_id": "ecom_02_trigger",
  "stage": 2,
  "status": "fail",
  "title": "Trigger selection list not searchable",
  "observed": "Starting point modal has no search/filter.",
  "expected": "Searchable trigger list.",
  "severity": "P2",
  "symptom_hash": "a1b2c3d4e5f6",
  "known_theme": "Trigger Selection List Not Searchable",
  "engineering_lane": "cjb_canvas_ui",
  "evidence": {
    "url": "https://admin.mailchimp.com/customer-journey/edit/12345",
    "timestamp": "2025-01-15T10:02:30Z",
    "screenshot": "screenshots/trigger-modal.png"
  },
  "fix_proposal": {
    "problem": "No search in trigger modal",
    "proposed_fix": "Add search/filter component",
    "effort": "S",
    "confidence": "H"
  }
}
```

### 8-Stage Taxonomy

| Stage | Name | Scope |
|-------|------|-------|
| 1 | Discover & Choose Intent | Templates, objectives, AI journey start |
| 2 | Define Entry & Audience | Starting points, triggers, audience |
| 3 | Design the Journey Map | Delays, splits, canvas layout |
| 4 | Compose Step Content | Email/SMS content per step |
| 5 | Target, Split & Personalize | Branches, segments, tags |
| 6 | Validate & Sandbox | Review before activation |
| 7 | Activate & Go Live | Turn on, triggers wired |
| 8 | Monitor, Measure & Improve | Reporting, KPIs |

### Severity Levels

| Level | Criteria |
|-------|----------|
| P0 | Data loss, live send risk, auth broken, journey won't save |
| P1 | Cannot complete majority flow without workaround |
| P2 | Confusing/slow; workaround exists |
| P3 | Polish / copy / minor UI |

## Report Output

The agent generates:

- **`reports/audit-report.html`** — full HTML report with KPI dashboard, stage-by-stage issue counts, deduped issue cards with fix proposals, and all step logs
- **`reports/fix-backlog.md`** — prioritized fix cards in markdown with 10-field format (problem, repro, severity, MRR proxy, root cause, proposed fix, engineering lane, roadmap link, validation, effort)
- **`findings/*.jsonl`** — raw structured findings
- **`screenshots/*.png`** — captured at P0/P1 findings

### Publishing to GitHub Pages

```bash
# Copy report to docs/ or use gh-pages branch
cp reports/audit-report.html docs/index.html
git add docs/ && git commit -m "Update audit report"
git push
```

## Extending

### Add a new persona

1. Create `personas/my_persona.md` (use `personas/custom_template.md` as a starting point)
2. Define the flow recipe in code or as JSON:

```python
from agent.flow_builder import FlowRecipe, FlowStep

my_recipe = FlowRecipe(
    persona="custom",
    journey_name="Scrawler_MyPersona_FlowName",
    description="What this flow tests",
    steps=[
        FlowStep("custom_00_nav", 1, "Navigate to CJB", "CJB loads"),
        FlowStep("custom_01_trigger", 2, "Set trigger", "Trigger saved"),
        # ... more steps
        FlowStep("custom_99_save", 6, "Save Draft", "Draft saved"),
    ],
)
```

3. Run: `python3 scripts/run_audit.py --persona custom`

### Add BigQuery recipes

Store flow recipes in BigQuery with the schema documented in `agent/bigquery_client.py`. The agent will fetch and parse them at runtime with `--use-bigquery`.

### Add new integrations

The `agent/browser.py` module provides a `BrowserBackend` abstract class. Implement it for new automation backends (e.g., Selenium, Puppeteer).

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

## Related

- [klaviyo-flows-competitive-analysis](https://github.com/deepakp1308/klaviyo-flows-competitive-analysis) — the parent competitive analysis repo where this agent was originally developed
- [Live competitive briefs](https://deepakp1308.github.io/klaviyo-flows-competitive-analysis/) — Klaviyo, Mailchimp, Shopify, and emerging threats

## Contributing

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Follow the existing code patterns and the 8-stage taxonomy
4. Add tests for new modules
5. Ensure `pytest tests/ -v` passes
6. Submit a PR with a clear description

### Code style

- Python 3.11+ with type hints
- `from __future__ import annotations` in all modules
- Findings must validate against `schemas/findings-schema.json`
- Never commit `.env`, JSONL findings, or screenshots

## License

[MIT](LICENSE)
