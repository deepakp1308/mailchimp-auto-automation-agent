"""Tests for the findings logger."""

import json
import tempfile
from pathlib import Path

from agent.config import AgentConfig
from agent.findings import FindingsLogger, symptom_hash, validate_finding


def test_symptom_hash_deterministic():
    h1 = symptom_hash("Trigger list not searchable", 2)
    h2 = symptom_hash("  trigger  list  NOT  searchable  ", 2)
    assert h1 == h2


def test_symptom_hash_differs_by_stage():
    h1 = symptom_hash("Same title", 1)
    h2 = symptom_hash("Same title", 2)
    assert h1 != h2


def test_validate_finding_valid():
    row = {
        "run_id": "2025-01-01",
        "persona": "ecom",
        "step_id": "ecom_00",
        "stage": 1,
        "status": "pass",
        "title": "Test",
        "observed": "OK",
        "expected": "OK",
        "severity": "—",
        "evidence": {"timestamp": "2025-01-01T00:00:00Z"},
    }
    assert validate_finding(row) == []


def test_validate_finding_missing_fields():
    errors = validate_finding({})
    assert len(errors) == 10  # all required fields missing


def test_validate_finding_invalid_persona():
    row = {
        "run_id": "x", "persona": "invalid", "step_id": "x", "stage": 1,
        "status": "pass", "title": "x", "observed": "x", "expected": "x",
        "severity": "—", "evidence": {},
    }
    errors = validate_finding(row)
    assert any("invalid persona" in e for e in errors)


def test_validate_finding_stage_out_of_range():
    row = {
        "run_id": "x", "persona": "ecom", "step_id": "x", "stage": 9,
        "status": "pass", "title": "x", "observed": "x", "expected": "x",
        "severity": "—", "evidence": {},
    }
    errors = validate_finding(row)
    assert any("stage must be 1-8" in e for e in errors)


def test_logger_writes_jsonl():
    with tempfile.TemporaryDirectory() as tmpdir:
        config = AgentConfig(findings_dir=Path(tmpdir))
        logger = FindingsLogger(config, run_id="test-run")
        logger.log_pass("ecom", "ecom_00", 1, "Test step", "Observed", "Expected")

        assert logger.count == 1
        lines = logger.output_path.read_text().strip().split("\n")
        assert len(lines) == 1
        row = json.loads(lines[0])
        assert row["status"] == "pass"
        assert row["persona"] == "ecom"


def test_dedupe_keeps_worst_severity():
    rows = [
        {"status": "fail", "title": "Same issue", "stage": 2, "severity": "P2"},
        {"status": "fail", "title": "Same issue", "stage": 2, "severity": "P0"},
        {"status": "pass", "title": "OK step", "stage": 1, "severity": "—"},
    ]
    deduped = FindingsLogger.dedupe_issues(rows)
    assert len(deduped) == 1
    assert deduped[0]["severity"] == "P0"
