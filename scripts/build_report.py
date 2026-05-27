#!/usr/bin/env python3
"""Standalone report builder — generate HTML from JSONL findings."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.config import AgentConfig
from agent.report_builder import build_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build HTML audit report from JSONL findings")
    parser.add_argument("--findings-dir", type=Path, default=None, help="Findings directory")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output HTML path")
    args = parser.parse_args()

    config = AgentConfig()
    if args.findings_dir:
        config.findings_dir = args.findings_dir

    output = build_report(config, output_path=args.output)
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
