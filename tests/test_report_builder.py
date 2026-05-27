"""Tests for the report builder."""

import json
import tempfile
from pathlib import Path

from agent.config import AgentConfig
from agent.report_builder import build_report, infer_known_theme


def test_infer_known_theme_trigger():
    theme = infer_known_theme("Trigger list issue", "Cannot search triggers")
    assert theme == "Trigger Selection List Not Searchable"


def test_infer_known_theme_template():
    theme = infer_known_theme("Template gallery", "Only e-commerce templates")
    assert theme == "Better Templates / Pre-built Flows"


def test_infer_known_theme_none():
    theme = infer_known_theme("Random title", "Random observation")
    assert theme is None


def test_build_report_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        config = AgentConfig(
            findings_dir=Path(tmpdir) / "findings",
            reports_dir=Path(tmpdir) / "reports",
        )
        (config.findings_dir).mkdir(parents=True)
        output = build_report(config)
        assert output.exists()
        html = output.read_text()
        assert "Auto-Automation Agent" in html
        assert "No findings yet." in html


def test_build_report_with_data():
    with tempfile.TemporaryDirectory() as tmpdir:
        findings_dir = Path(tmpdir) / "findings"
        findings_dir.mkdir()
        reports_dir = Path(tmpdir) / "reports"

        row = {
            "run_id": "test", "persona": "ecom", "step_id": "ecom_00",
            "stage": 1, "status": "fail", "title": "Test issue",
            "observed": "Bad thing happened", "expected": "Good thing",
            "severity": "P1", "evidence": {"timestamp": "2025-01-01T00:00:00Z"},
        }
        (findings_dir / "run-test.jsonl").write_text(json.dumps(row) + "\n")

        config = AgentConfig(findings_dir=findings_dir, reports_dir=reports_dir)
        output = build_report(config)
        html = output.read_text()
        assert "Test issue" in html
        assert "P1" in html
        assert "ecom" in html
