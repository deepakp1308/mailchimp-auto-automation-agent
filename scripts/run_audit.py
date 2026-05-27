#!/usr/bin/env python3
"""Main entry point — run a full CJB automation audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.browser import create_browser
from agent.bigquery_client import fetch_recipes_from_bq, parse_bq_recipe
from agent.config import AgentConfig
from agent.findings import FindingsLogger
from agent.flow_builder import BUILTIN_RECIPES, FlowBuilder


def main() -> int:
    parser = argparse.ArgumentParser(description="Mailchimp Auto-Automation Agent")
    parser.add_argument(
        "--persona", "-p",
        choices=["ecom", "proserv", "all"],
        default="all",
        help="Which persona to run (default: all)",
    )
    parser.add_argument(
        "--backend", "-b",
        choices=["playwright", "mcp"],
        default="playwright",
        help="Browser backend (default: playwright)",
    )
    parser.add_argument("--env-file", type=Path, default=Path(".env"), help="Path to .env file")
    parser.add_argument("--headed", action="store_true", help="Run browser in headed mode")
    parser.add_argument("--use-bigquery", action="store_true", help="Fetch recipes from BigQuery")
    parser.add_argument("--run-id", type=str, default=None, help="Override run ID")
    args = parser.parse_args()

    config = AgentConfig.from_env(args.env_file)
    config.browser_backend = args.backend
    config.headless = not args.headed

    errors = config.validate()
    if errors:
        for e in errors:
            print(f"Config error: {e}", file=sys.stderr)
        return 1

    logger = FindingsLogger(config, run_id=args.run_id)
    browser = create_browser(config)

    recipes = []
    if args.use_bigquery:
        bq_rows = fetch_recipes_from_bq(config)
        recipes = [parse_bq_recipe(r) for r in bq_rows]

    if not recipes:
        if args.persona == "all":
            recipes = [BUILTIN_RECIPES["ecom"], BUILTIN_RECIPES["proserv"]]
        else:
            recipes = [BUILTIN_RECIPES[args.persona]]

    try:
        browser.launch()
        builder = FlowBuilder(browser, config, logger)
        failures = builder.run_full_audit(recipes)
    finally:
        browser.close()

    print(f"\nAudit complete: {logger.count} findings logged to {logger.output_path}")
    print(f"Failures/blocked: {failures}")
    return 1 if failures > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
