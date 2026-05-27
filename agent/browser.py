"""Browser automation layer — abstracts Playwright and Cursor Browser MCP backends."""

from __future__ import annotations

import re
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .config import AgentConfig


class BrowserBackend(ABC):
    """Common interface for browser automation."""

    @abstractmethod
    def launch(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def goto(self, url: str, timeout_ms: int = 60_000) -> str: ...

    @abstractmethod
    def current_url(self) -> str: ...

    @abstractmethod
    def fill(self, selector: str, value: str, timeout_ms: int = 15_000) -> None: ...

    @abstractmethod
    def click(self, selector: str, timeout_ms: int = 5_000) -> None: ...

    @abstractmethod
    def screenshot(self, path: Path, full_page: bool = False) -> Path | None: ...

    @abstractmethod
    def wait_for_url(self, pattern: str, timeout_ms: int = 90_000) -> bool: ...

    @abstractmethod
    def locator_visible(self, selector: str, timeout_ms: int = 2_000) -> bool: ...

    @abstractmethod
    def snapshot(self) -> str: ...


class PlaywrightBackend(BrowserBackend):
    """Playwright-based browser automation."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self._pw: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._page: Any = None

    def launch(self) -> None:
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=self.config.headless)
        self._context = self._browser.new_context(
            viewport={
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            }
        )
        self._page = self._context.new_page()

    def close(self) -> None:
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()

    def goto(self, url: str, timeout_ms: int = 60_000) -> str:
        self._page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        return self._page.url

    def current_url(self) -> str:
        return self._page.url

    def fill(self, selector: str, value: str, timeout_ms: int = 15_000) -> None:
        self._page.fill(selector, value, timeout=timeout_ms)

    def click(self, selector: str, timeout_ms: int = 5_000) -> None:
        self._page.locator(selector).first.click(timeout=timeout_ms)

    def screenshot(self, path: Path, full_page: bool = False) -> Path | None:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._page.screenshot(path=str(path), full_page=full_page)
            return path
        except Exception:
            return None

    def wait_for_url(self, pattern: str, timeout_ms: int = 90_000) -> bool:
        try:
            self._page.wait_for_url(re.compile(pattern), timeout=timeout_ms)
            return True
        except Exception:
            return False

    def locator_visible(self, selector: str, timeout_ms: int = 2_000) -> bool:
        try:
            return self._page.locator(selector).first.is_visible(timeout=timeout_ms)
        except Exception:
            return False

    def snapshot(self) -> str:
        return self._page.content()

    @property
    def page(self):
        """Direct access to Playwright page for advanced operations."""
        return self._page


class MCPBrowserBackend(BrowserBackend):
    """Cursor Browser MCP backend — delegates to IDE browser tools.

    This is a stub that records commands for the Cursor agent to execute
    via browser_navigate, browser_click, browser_fill, etc.
    In practice, when running inside a Cursor skill, the agent orchestrates
    MCP calls directly. This class provides the same interface for logging
    and flow-builder compatibility.
    """

    def __init__(self, config: AgentConfig):
        self.config = config
        self._url = ""
        self._commands: list[dict] = []

    def launch(self) -> None:
        self._commands.append({"action": "launch", "note": "MCP browser managed by Cursor IDE"})

    def close(self) -> None:
        self._commands.append({"action": "close"})

    def goto(self, url: str, timeout_ms: int = 60_000) -> str:
        self._url = url
        self._commands.append({"action": "browser_navigate", "url": url})
        return url

    def current_url(self) -> str:
        return self._url

    def fill(self, selector: str, value: str, timeout_ms: int = 15_000) -> None:
        self._commands.append({"action": "browser_fill", "selector": selector, "value": value})

    def click(self, selector: str, timeout_ms: int = 5_000) -> None:
        self._commands.append({"action": "browser_click", "selector": selector})

    def screenshot(self, path: Path, full_page: bool = False) -> Path | None:
        self._commands.append({"action": "browser_take_screenshot", "path": str(path)})
        return path

    def wait_for_url(self, pattern: str, timeout_ms: int = 90_000) -> bool:
        self._commands.append({"action": "wait_for_url", "pattern": pattern})
        return True

    def locator_visible(self, selector: str, timeout_ms: int = 2_000) -> bool:
        self._commands.append({"action": "browser_snapshot", "check": selector})
        return True

    def snapshot(self) -> str:
        self._commands.append({"action": "browser_snapshot"})
        return ""

    @property
    def commands(self) -> list[dict]:
        return list(self._commands)


def create_browser(config: AgentConfig) -> BrowserBackend:
    """Factory: return the right backend based on config."""
    if config.browser_backend == "mcp":
        return MCPBrowserBackend(config)
    return PlaywrightBackend(config)


def dismiss_cookies(browser: BrowserBackend) -> None:
    """Attempt to dismiss cookie / consent banners."""
    for selector in [
        'button:has-text("Dismiss")',
        'button:has-text("Accept All")',
        'button:has-text("Accept all")',
        "#onetrust-accept-btn-handler",
    ]:
        try:
            if browser.locator_visible(selector, timeout_ms=2_000):
                browser.click(selector, timeout_ms=3_000)
                return
        except Exception:
            continue


def login_mailchimp(browser: BrowserBackend, config: AgentConfig) -> bool:
    """Authenticate to Mailchimp. Returns True on success."""
    browser.goto("https://login.mailchimp.com/", timeout_ms=60_000)
    dismiss_cookies(browser)
    time.sleep(1)

    browser.fill(
        'input[name="username"], input#username, input[type="email"]',
        config.mc_email,
        timeout_ms=15_000,
    )

    for btn in ['button:has-text("Log in")', 'button:has-text("Continue")', 'button[type="submit"]']:
        try:
            browser.click(btn, timeout_ms=5_000)
            break
        except Exception:
            continue

    time.sleep(2)

    try:
        browser.fill('input[type="password"]', config.mc_password, timeout_ms=15_000)
    except Exception:
        return False

    for btn in ['button:has-text("Log in")', 'button:has-text("Continue")', 'button[type="submit"]']:
        try:
            browser.click(btn, timeout_ms=5_000)
            break
        except Exception:
            continue

    return browser.wait_for_url(
        r"admin\.mailchimp\.com|mailchimp\.com/.*dashboard",
        timeout_ms=90_000,
    )
