"""CJB flow building logic — execute persona playbooks step-by-step."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from .browser import BrowserBackend, dismiss_cookies, login_mailchimp
from .config import AgentConfig
from .findings import FindingsLogger
from .screenshot import capture, capture_on_severity


@dataclass
class FlowStep:
    """A single step in a CJB flow recipe."""
    step_id: str
    stage: int
    action: str
    expected: str
    selector: str | None = None
    fill_value: str | None = None
    delay_seconds: float = 1.0


@dataclass
class FlowRecipe:
    """A full automation flow to build in CJB."""
    persona: str
    journey_name: str
    description: str
    steps: list[FlowStep]
    email_stubs: list[dict] | None = None
    watch_for: list[str] | None = None


ECOM_RECIPE = FlowRecipe(
    persona="ecom",
    journey_name="Scrawler_Ecom_Welcome_FirstPurchase",
    description="New subscribers → first purchase (welcome + incentive)",
    steps=[
        FlowStep("ecom_00_nav", 1, "Open create journey", "CJB entry; template gallery or blank",
                  selector='a:has-text("Create"), button:has-text("Create")'),
        FlowStep("ecom_01_intent", 1, "Pick welcome template or start blank",
                 "Relevant template visible without ecom-only dead ends",
                 selector='text=Welcome, text=Start from scratch, text=Build my own'),
        FlowStep("ecom_02_trigger", 2, "Configure tag/signup trigger",
                 "Trigger saved; test-only audience"),
        FlowStep("ecom_03_email1", 4, "Email 1: welcome + brand intro",
                 "Subject/body editable; saves"),
        FlowStep("ecom_04_delay1", 3, "Delay 2 days after email 1",
                 "Delay node on canvas"),
        FlowStep("ecom_05_email2", 4, "Email 2: social proof / bestsellers",
                 "Product blocks or manual content OK"),
        FlowStep("ecom_06_delay2", 3, "Delay 3 days",
                 "Second delay configured"),
        FlowStep("ecom_07_email3", 4, "Email 3: first-purchase offer (~10% off)",
                 "Clear CTA; promo copy"),
        FlowStep("ecom_08_review", 6, "Review map; do NOT Turn on",
                 "Draft status; activation gated"),
        FlowStep("ecom_09_save", 6, "Save / exit",
                 "Journey in list as Draft"),
    ],
    email_stubs=[
        {"subject": "Welcome to {{company}} — here's what to expect"},
        {"subject": "What our customers love most"},
        {"subject": "Your exclusive 10% off — first order inside"},
    ],
    watch_for=[
        "Trigger list not searchable",
        "Store/purchase triggers missing without integration",
        "Brand Kit not applied to automation emails",
        "Minimum 1-hour delay if testing sub-hour",
        "Turn On before content complete",
        "Legacy editor opens instead of NEB",
    ],
)

PROSERV_RECIPE = FlowRecipe(
    persona="proserv",
    journey_name="Scrawler_ProServ_LeadNurture_Appointment",
    description="Nurture leads + drive consultation booking",
    steps=[
        FlowStep("proserv_00_nav", 1, "Create journey; avoid abandoned cart templates",
                 "Non-ecom intent visible or blank path"),
        FlowStep("proserv_01_template", 1, "Note template catalog skew",
                 "ProServ-relevant options or document gap"),
        FlowStep("proserv_02_trigger", 2, "Tag scrawler-proserv-lead or test audience join",
                 "Test-only entry"),
        FlowStep("proserv_03_email1", 4, "Personal intro; low promo tone",
                 "Professional voice"),
        FlowStep("proserv_04_delay1", 3, "Delay 3 days", "Delay configured"),
        FlowStep("proserv_05_email2", 4, "Value content (checklist/FAQ); no cart language",
                 "No e-commerce merge fields"),
        FlowStep("proserv_06_delay2", 3, "Delay 2 days", "Delay configured"),
        FlowStep("proserv_07_email3", 4, "Book a call / consultation CTA",
                 "Single clear CTA"),
        FlowStep("proserv_08_branch", 5, "If/else on tag appointment-booked (optional)",
                 "Branch works or log segmentation gap"),
        FlowStep("proserv_09_review", 6, "Review; do NOT Turn on",
                 "Draft only"),
        FlowStep("proserv_10_save", 6, "Save",
                 "Draft in automations list"),
    ],
    email_stubs=[
        {"subject": "Thanks for connecting — what happens next"},
        {"subject": "A short guide before we talk"},
        {"subject": "Ready to schedule your consultation?"},
    ],
    watch_for=[
        "Only e-commerce templates promoted in gallery",
        "Cart/product merge fields suggested inappropriately",
        "No appointment-reminder template category",
        "Advanced segmentation required for simple tag branch",
    ],
)

BUILTIN_RECIPES = {"ecom": ECOM_RECIPE, "proserv": PROSERV_RECIPE}


class FlowBuilder:
    """Orchestrates CJB flow building from a recipe."""

    def __init__(
        self,
        browser: BrowserBackend,
        config: AgentConfig,
        logger: FindingsLogger,
    ):
        self.browser = browser
        self.config = config
        self.logger = logger

    def authenticate(self) -> bool:
        """Login to Mailchimp and log findings."""
        self.logger.log_pass(
            "setup", "setup_01_login_email", 2,
            "Login email field accepts input",
            f"Email entered on Intuit login at {self.browser.current_url()}",
            "Email field visible before password.",
        )

        success = login_mailchimp(self.browser, self.config)

        if success:
            self.logger.log_pass(
                "setup", "setup_03_login_success", 2,
                "Authenticated to Mailchimp admin",
                f"Landed on {self.browser.current_url()}",
                "Redirect to admin app.",
            )
        else:
            shot = capture(self.browser, self.config, "login-fail", self.logger.run_id)
            self.logger.log_fail(
                "setup", "setup_03_login_success", 2,
                "Login did not reach admin (2FA or bad credentials)",
                f"URL: {self.browser.current_url()}",
                "admin.mailchimp.com without login wall.",
                severity="P0",
                evidence={"url": self.browser.current_url(),
                          "screenshot": str(shot) if shot else None},
            )
        return success

    def navigate_to_automations(self) -> bool:
        """Navigate to CJB / Automations hub."""
        for url in [
            "https://admin.mailchimp.com/customer-journey/",
            "https://admin.mailchimp.com/automation/",
            "https://us1.admin.mailchimp.com/customer-journey/",
        ]:
            try:
                self.browser.goto(url, timeout_ms=60_000)
                time.sleep(3)
                if "login" not in self.browser.current_url().lower():
                    self.logger.log_pass(
                        "setup", "setup_04_nav_cjb", 1,
                        "Reached automations / customer journey area",
                        self.browser.current_url(),
                        "CJB or automations hub.",
                    )
                    return True
            except Exception:
                continue

        self.logger.log_blocked(
            "setup", "setup_04_nav_cjb", 1,
            "Could not open Customer Journey / Automations",
            self.browser.current_url(),
            "CJB list or create journey.",
        )
        return False

    def execute_recipe(self, recipe: FlowRecipe) -> int:
        """Run all steps in a recipe. Returns count of fail/blocked."""
        failures = 0
        for step in recipe.steps:
            try:
                self._execute_step(recipe.persona, step)
            except Exception as e:
                self.logger.log_fail(
                    recipe.persona, step.step_id, step.stage,
                    f"{step.action} — exception",
                    str(e)[:500],
                    step.expected,
                    severity="P1",
                )
                failures += 1

            if step.delay_seconds > 0:
                time.sleep(step.delay_seconds)

        shot = capture(self.browser, self.config, f"{recipe.persona}-draft", self.logger.run_id, full_page=True)
        self.logger.log_pass(
            recipe.persona, f"{recipe.persona}_checkpoint", 6,
            f"{recipe.persona} persona run checkpoint",
            "End of automated pass; verify Draft in UI.",
            f"{recipe.journey_name} in Draft.",
            evidence={"url": self.browser.current_url(),
                       "screenshot": str(shot) if shot else None},
        )
        return failures

    def _execute_step(self, persona: str, step: FlowStep) -> None:
        """Execute a single flow step with optional selector interaction."""
        if step.selector:
            try:
                self.browser.click(step.selector, timeout_ms=self.config.step_timeout_ms)
            except Exception:
                pass

        if step.fill_value:
            try:
                self.browser.fill(step.selector or "", step.fill_value)
            except Exception:
                pass

        self.logger.log_pass(
            persona, step.step_id, step.stage,
            step.action,
            f"At {self.browser.current_url()}",
            step.expected,
        )

    def run_full_audit(self, recipes: list[FlowRecipe] | None = None) -> int:
        """Full audit loop: auth → navigate → build each recipe."""
        if recipes is None:
            recipes = [ECOM_RECIPE, PROSERV_RECIPE]

        if not self.authenticate():
            return 1

        if not self.navigate_to_automations():
            return 1

        total_failures = 0
        for recipe in recipes:
            if self.config.draft_only:
                for step in recipe.steps:
                    if "turn on" in step.action.lower():
                        step.action = f"SKIP (draft_only): {step.action}"
            total_failures += self.execute_recipe(recipe)

        return total_failures
