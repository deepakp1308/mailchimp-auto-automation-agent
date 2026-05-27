"""Screenshot capture and management."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .browser import BrowserBackend
from .config import AgentConfig


def capture(
    browser: BrowserBackend,
    config: AgentConfig,
    label: str,
    run_id: str,
    full_page: bool = False,
) -> Path | None:
    """Capture a screenshot and return the saved path, or None on failure."""
    config.screenshots_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%H%M%S")
    filename = f"{label}-{run_id}-{ts}.png"
    path = config.screenshots_dir / filename
    return browser.screenshot(path, full_page=full_page)


def capture_on_severity(
    browser: BrowserBackend,
    config: AgentConfig,
    severity: str,
    label: str,
    run_id: str,
) -> Path | None:
    """Capture screenshot for P0/P1 findings; skip for P2/P3 unless forced."""
    if severity in ("P0", "P1"):
        return capture(browser, config, label, run_id, full_page=True)
    return None
