import pytest

from fakes import FakeWorkspace
from wsit import plan
from wsit.onboarding import NewStarter, ascii_slug, load_templates, plan_onboarding, primary_email

TEMPLATES = {
    "support": {
        "org_unit": "/Staff/Support",
        "groups": ["all@example.com", "support@example.com"],
        "saas": ["Slack"],
        "device": "standard laptop",
    }
}
PERSON = NewStarter("Łucja", "Żółkiewska", "support", "boss@example.com", "2027-03-01")


@pytest.mark.parametrize("text,expected", [
    ("Przemysław", "przemyslaw"),
    ("Żółkiewska", "zolkiewska"),
    ("Anna-Maria", "anna-maria"),
    ("  Van der Berg ", "van-der-berg"),
])
def test_ascii_slug(text, expected):
    assert ascii_slug(text) == expected


def test_primary_email():
    assert primary_email("Łucja", "Żółkiewska", "example.com") == "lucja.zolkiewska@example.com"


def test_plan_creates_user_in_org_unit_and_adds_groups():
    workspace = FakeWorkspace()
    steps, email = plan_onboarding(workspace, PERSON, TEMPLATES, "example.com", password="Temp-123")
    plan.run(steps, apply=True, log=lambda line: None)

    assert email == "lucja.zolkiewska@example.com"
    created = workspace.users[email]
    assert created["orgUnitPath"] == "/Staff/Support"
    assert created["changePasswordAtNextLogin"] is True
    assert ("add_to_group", "support@example.com", email) in workspace.calls
    assert sum(step.manual for step in steps) == 3  # Slack, device, sign-in instructions


def test_preview_changes_nothing():
    workspace = FakeWorkspace()
    steps, _ = plan_onboarding(workspace, PERSON, TEMPLATES, "example.com")
    lines = plan.run(steps, apply=False, log=lambda line: None)
    assert workspace.calls == []
    assert lines[-1].startswith("Preview only")


def test_existing_account_is_refused():
    workspace = FakeWorkspace(users={"lucja.zolkiewska@example.com": {"id": "1"}})
    with pytest.raises(ValueError, match="already exists"):
        plan_onboarding(workspace, PERSON, TEMPLATES, "example.com")


def test_unknown_role_is_refused():
    person = NewStarter("A", "B", "sales", "boss@example.com", "2027-03-01")
    with pytest.raises(ValueError, match="Unknown role"):
        plan_onboarding(FakeWorkspace(), person, TEMPLATES, "example.com")


def test_example_templates_load():
    templates = load_templates("config/role-templates.yaml")
    assert {"customer-support", "engineering", "finance"} <= set(templates)
