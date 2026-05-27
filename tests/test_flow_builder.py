"""Tests for the flow builder."""

from agent.flow_builder import ECOM_RECIPE, PROSERV_RECIPE, FlowRecipe, FlowStep


def test_ecom_recipe_structure():
    assert ECOM_RECIPE.persona == "ecom"
    assert ECOM_RECIPE.journey_name == "Scrawler_Ecom_Welcome_FirstPurchase"
    assert len(ECOM_RECIPE.steps) == 10
    assert all(isinstance(s, FlowStep) for s in ECOM_RECIPE.steps)


def test_proserv_recipe_structure():
    assert PROSERV_RECIPE.persona == "proserv"
    assert PROSERV_RECIPE.journey_name == "Scrawler_ProServ_LeadNurture_Appointment"
    assert len(PROSERV_RECIPE.steps) == 11
    assert all(isinstance(s, FlowStep) for s in PROSERV_RECIPE.steps)


def test_ecom_stages_valid():
    for step in ECOM_RECIPE.steps:
        assert 1 <= step.stage <= 8, f"Step {step.step_id} has invalid stage {step.stage}"


def test_proserv_stages_valid():
    for step in PROSERV_RECIPE.steps:
        assert 1 <= step.stage <= 8, f"Step {step.step_id} has invalid stage {step.stage}"


def test_no_turn_on_in_recipes():
    for recipe in [ECOM_RECIPE, PROSERV_RECIPE]:
        for step in recipe.steps:
            assert "turn on" not in step.action.lower() or "do not" in step.action.lower(), \
                f"Step {step.step_id} must not activate flows"


def test_custom_recipe_creation():
    recipe = FlowRecipe(
        persona="custom",
        journey_name="Test_Journey",
        description="Test",
        steps=[
            FlowStep("test_01", 1, "Navigate", "Page loads"),
            FlowStep("test_02", 6, "Save", "Draft saved"),
        ],
    )
    assert len(recipe.steps) == 2
    assert recipe.persona == "custom"
