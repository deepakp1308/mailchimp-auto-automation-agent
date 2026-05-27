#!/usr/bin/env python3
"""Seed sample findings data for testing report generation."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.config import AgentConfig
from agent.findings import FindingsLogger

SAMPLE_FINDINGS = [
    dict(
        persona="setup", step_id="setup_01_login_email", stage=2, status="pass",
        title="Login email field accepts input",
        observed="Email entered on Intuit login page.",
        expected="Email field visible before password.",
        severity="—",
    ),
    dict(
        persona="setup", step_id="setup_03_login_success", stage=2, status="pass",
        title="Authenticated to Mailchimp admin",
        observed="Landed on admin.mailchimp.com/account/",
        expected="Redirect to admin app.",
        severity="—",
    ),
    dict(
        persona="ecom", step_id="ecom_00_nav", stage=1, status="pass",
        title="Navigated to Create Journey",
        observed="Template gallery opened with welcome templates visible.",
        expected="CJB entry; template gallery or blank.",
        severity="—",
    ),
    dict(
        persona="ecom", step_id="ecom_02_trigger", stage=2, status="fail",
        title="Trigger selection list not searchable",
        observed="Starting point modal has no search/filter. Scrolled through 40+ options.",
        expected="Searchable trigger list for quick tag/signup selection.",
        severity="P2",
        known_theme="Trigger Selection List Not Searchable",
        engineering_lane="cjb_canvas_ui",
        fix_proposal={
            "problem": "Starting point modal has no search/filter",
            "repro_steps": ["Open CJB", "Click Starting Point", "Observe no search bar"],
            "root_cause_hypothesis": "Modal uses flat list without search component",
            "proposed_fix": "Add search/filter to Starting Points modal",
            "effort": "S",
            "confidence": "H",
        },
    ),
    dict(
        persona="ecom", step_id="ecom_03_email1", stage=4, status="pass",
        title="Welcome email created successfully",
        observed="Subject and body editable in NEB. Saved without errors.",
        expected="Subject/body editable; saves.",
        severity="—",
    ),
    dict(
        persona="proserv", step_id="proserv_01_template", stage=1, status="fail",
        title="Template gallery skews e-commerce",
        observed="Gallery shows 12 templates, 10 are e-commerce. No ProServ category.",
        expected="ProServ-relevant templates or clear blank path.",
        severity="P2",
        known_theme="Better Templates / Pre-built Flows",
        engineering_lane="template_catalog",
    ),
    dict(
        persona="proserv", step_id="proserv_08_branch", stage=5, status="blocked",
        title="Tag-based if/else requires advanced segmentation",
        observed="Simple tag branch on 'appointment-booked' blocked — requires pre-built segment.",
        expected="Tag-based if/else without pre-audience segmentation.",
        severity="P1",
        known_theme="Advanced Segmentation in CJB",
        engineering_lane="cjb_canvas_ui",
    ),
]


def main() -> None:
    config = AgentConfig()
    logger = FindingsLogger(config, run_id="sample-2025-01-01")

    for finding in SAMPLE_FINDINGS:
        logger.log(**finding)

    print(f"Seeded {len(SAMPLE_FINDINGS)} sample findings to {logger.output_path}")


if __name__ == "__main__":
    main()
