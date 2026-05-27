"""BigQuery integration for sourcing flow recipes and product health data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import AgentConfig
from .flow_builder import FlowRecipe, FlowStep


def fetch_recipes_from_bq(config: AgentConfig) -> list[dict]:
    """Query BigQuery for automation flow recipes.

    Expected table schema:
      persona STRING, journey_name STRING, description STRING,
      steps ARRAY<STRUCT<step_id STRING, stage INT64, action STRING, expected STRING>>,
      email_stubs ARRAY<STRUCT<subject STRING>>,
      watch_for ARRAY<STRING>

    Returns raw dicts; use parse_bq_recipe() to convert.
    """
    if not config.bq_project or not config.bq_dataset or not config.bq_table:
        print("BigQuery not configured — skipping recipe fetch")
        return []

    try:
        from google.cloud import bigquery
    except ImportError:
        print("google-cloud-bigquery not installed — pip install google-cloud-bigquery")
        return []

    client = bigquery.Client(project=config.bq_project)
    query = f"""
        SELECT persona, journey_name, description, steps, email_stubs, watch_for
        FROM `{config.bq_project}.{config.bq_dataset}.{config.bq_table}`
        WHERE active = TRUE
        ORDER BY persona
    """
    results = client.query(query).result()
    return [dict(row) for row in results]


def parse_bq_recipe(row: dict) -> FlowRecipe:
    """Convert a BigQuery row dict into a FlowRecipe."""
    steps = []
    for s in row.get("steps", []):
        steps.append(FlowStep(
            step_id=s["step_id"],
            stage=s["stage"],
            action=s["action"],
            expected=s["expected"],
            selector=s.get("selector"),
            fill_value=s.get("fill_value"),
        ))
    return FlowRecipe(
        persona=row["persona"],
        journey_name=row["journey_name"],
        description=row.get("description", ""),
        steps=steps,
        email_stubs=row.get("email_stubs"),
        watch_for=row.get("watch_for"),
    )


def load_recipes_from_json(path: Path) -> list[FlowRecipe]:
    """Load recipes from a local JSON file (same schema as BQ output)."""
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = [data]
    return [parse_bq_recipe(row) for row in data]
