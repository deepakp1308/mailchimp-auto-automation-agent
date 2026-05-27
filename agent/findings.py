"""JSONL findings logger — validates against findings-schema.json."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import AgentConfig

REQUIRED_FIELDS = (
    "run_id", "persona", "step_id", "stage", "status",
    "title", "observed", "expected", "severity", "evidence",
)

VALID_PERSONAS = {"ecom", "proserv", "setup", "custom"}
VALID_STATUSES = {"pass", "fail", "blocked"}
VALID_SEVERITIES = {"P0", "P1", "P2", "P3", "—"}


def symptom_hash(title: str, stage: int) -> str:
    """Deterministic hash for dedup: normalized title + stage."""
    norm = re.sub(r"\s+", " ", title.lower().strip())
    return hashlib.sha256(f"{stage}:{norm}".encode()).hexdigest()[:12]


def validate_finding(row: dict) -> list[str]:
    """Return list of validation errors (empty = valid)."""
    errors = []
    for f in REQUIRED_FIELDS:
        if f not in row:
            errors.append(f"missing required field: {f}")
    if row.get("persona") and row["persona"] not in VALID_PERSONAS:
        errors.append(f"invalid persona: {row['persona']}")
    if row.get("status") and row["status"] not in VALID_STATUSES:
        errors.append(f"invalid status: {row['status']}")
    if row.get("severity") and row["severity"] not in VALID_SEVERITIES:
        errors.append(f"invalid severity: {row['severity']}")
    stage = row.get("stage")
    if stage is not None and (not isinstance(stage, int) or stage < 1 or stage > 8):
        errors.append(f"stage must be 1-8, got: {stage}")
    return errors


class FindingsLogger:
    """Append-only JSONL logger for a single audit run."""

    def __init__(self, config: AgentConfig, run_id: str | None = None):
        self.config = config
        self.run_id = run_id or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.findings_dir = config.findings_dir
        self.findings_dir.mkdir(parents=True, exist_ok=True)
        self.output_path = self.findings_dir / f"run-{self.run_id}.jsonl"
        self._count = 0

    def log(self, **kwargs: Any) -> dict:
        """Log a single finding. Returns the enriched row dict."""
        row = dict(kwargs)
        row.setdefault("run_id", self.run_id)
        row.setdefault("evidence", {})
        row["evidence"].setdefault("timestamp", datetime.now(timezone.utc).isoformat())

        if "symptom_hash" not in row and row.get("title") and row.get("stage"):
            row["symptom_hash"] = symptom_hash(row["title"], row["stage"])

        errors = validate_finding(row)
        if errors:
            row["_validation_warnings"] = errors

        with self.output_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

        self._count += 1
        status = row.get("status", "?")
        step = row.get("step_id", "?")
        title = row.get("title", "")
        print(f"  [{status}] {step}: {title}")
        return row

    def log_pass(self, persona: str, step_id: str, stage: int, title: str,
                 observed: str, expected: str, **extra: Any) -> dict:
        return self.log(
            persona=persona, step_id=step_id, stage=stage, status="pass",
            title=title, observed=observed, expected=expected, severity="—", **extra,
        )

    def log_fail(self, persona: str, step_id: str, stage: int, title: str,
                 observed: str, expected: str, severity: str = "P2", **extra: Any) -> dict:
        return self.log(
            persona=persona, step_id=step_id, stage=stage, status="fail",
            title=title, observed=observed, expected=expected, severity=severity, **extra,
        )

    def log_blocked(self, persona: str, step_id: str, stage: int, title: str,
                    observed: str, expected: str, severity: str = "P1", **extra: Any) -> dict:
        return self.log(
            persona=persona, step_id=step_id, stage=stage, status="blocked",
            title=title, observed=observed, expected=expected, severity=severity, **extra,
        )

    @property
    def count(self) -> int:
        return self._count

    @staticmethod
    def load_findings(findings_dir: Path) -> list[dict]:
        """Load all JSONL findings from a directory."""
        rows: list[dict] = []
        if not findings_dir.is_dir():
            return rows
        for path in sorted(findings_dir.glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return rows

    @staticmethod
    def dedupe_issues(rows: list[dict]) -> list[dict]:
        """Keep worst severity per symptom_hash for fail/blocked only."""
        by_hash: dict[str, dict] = {}
        sev_rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "—": 9}
        for r in rows:
            if r.get("status") == "pass":
                continue
            h = r.get("symptom_hash") or symptom_hash(
                r.get("title", ""), r.get("stage", 0)
            )
            r["symptom_hash"] = h
            prev = by_hash.get(h)
            if not prev or sev_rank.get(r.get("severity", "P3"), 9) < sev_rank.get(
                prev.get("severity", "P3"), 9
            ):
                by_hash[h] = r
        return sorted(
            by_hash.values(),
            key=lambda x: (sev_rank.get(x.get("severity", "P3"), 9), x.get("stage", 0)),
        )
