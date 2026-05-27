"""Configuration management for the Auto-Automation Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

DEFAULT_FINDINGS_DIR = ROOT / "findings"
DEFAULT_SCREENSHOTS_DIR = ROOT / "screenshots"
DEFAULT_REPORTS_DIR = ROOT / "reports"
DEFAULT_PERSONAS_DIR = ROOT / "personas"


@dataclass
class AgentConfig:
    """All runtime configuration for a single audit run."""

    mc_email: str = ""
    mc_password: str = ""
    mc_account_label: str = "default"

    persona: str = "ecom"
    headless: bool = True
    browser_backend: str = "playwright"  # "playwright" | "mcp"

    findings_dir: Path = DEFAULT_FINDINGS_DIR
    screenshots_dir: Path = DEFAULT_SCREENSHOTS_DIR
    reports_dir: Path = DEFAULT_REPORTS_DIR
    personas_dir: Path = DEFAULT_PERSONAS_DIR

    bq_project: str = ""
    bq_dataset: str = ""
    bq_table: str = ""

    viewport_width: int = 1440
    viewport_height: int = 900

    max_login_retries: int = 2
    max_step_retries: int = 3
    step_timeout_ms: int = 60_000

    draft_only: bool = True  # SAFETY: never set to False in production

    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls, env_path: Path | None = None) -> AgentConfig:
        """Load config from .env file and/or environment variables.

        Env vars override .env file values.
        """
        env: dict[str, str] = {}

        if env_path and env_path.is_file():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")

        for k in (
            "MC_EMAIL", "MC_PASSWORD", "MC_ACCOUNT_LABEL",
            "BROWSER_BACKEND", "HEADLESS",
            "BQ_PROJECT", "BQ_DATASET", "BQ_TABLE",
        ):
            if os.environ.get(k):
                env[k] = os.environ[k]

        return cls(
            mc_email=env.get("MC_EMAIL", ""),
            mc_password=env.get("MC_PASSWORD", ""),
            mc_account_label=env.get("MC_ACCOUNT_LABEL", "default"),
            browser_backend=env.get("BROWSER_BACKEND", "playwright"),
            headless=env.get("HEADLESS", "true").lower() in ("true", "1", "yes"),
            bq_project=env.get("BQ_PROJECT", ""),
            bq_dataset=env.get("BQ_DATASET", ""),
            bq_table=env.get("BQ_TABLE", ""),
        )

    def validate(self) -> list[str]:
        """Return a list of validation errors (empty = valid)."""
        errors = []
        if not self.mc_email:
            errors.append("MC_EMAIL is required")
        if not self.mc_password:
            errors.append("MC_PASSWORD is required")
        if not self.draft_only:
            errors.append("SAFETY: draft_only must be True — never activate live flows")
        return errors
