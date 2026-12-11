import pytest

from fakes import FakeWorkspace
from wsit import plan
from wsit.offboarding import plan_offboarding

LEAVER = "anna@example.com"
HANDOVER = "jan@example.com"


def workspace(**overrides):
    users = {
        LEAVER: {"id": "u-anna", "primaryEmail": LEAVER, "suspended": False, "isAdmin": False},
        HANDOVER: {"id": "u-jan", "primaryEmail": HANDOVER},
    }
    users[LEAVER].update(overrides)
    return FakeWorkspace(
        users=users,
        groups={LEAVER: ["all@example.com", "support@example.com"]},
        tokens={LEAVER: [{"clientId": "abc.apps.googleusercontent.com", "displayText": "Calendar sync"}]},
        app_passwords={LEAVER: [{"codeId": 7, "name": "Old mail client"}]},
    )


def apply(ws, **kwargs):
    steps = plan_offboarding(ws, LEAVER, HANDOVER, "/Leavers", **kwargs)
    plan.run(steps, apply=True, log=lambda line: None)
    return steps


def test_full_offboarding_order():
    ws = workspace()
    apply(ws)
    names = [call[0] for call in ws.calls]
    assert names == [
        "sign_out",
        "delete_token",
        "delete_app_password",
        "invalidate_backup_codes",
        "remove_from_group",
        "remove_from_group",
        "transfer_drive",
        "update_user",
    ]
    assert ws.calls[-2] == ("transfer_drive", "u-anna", "u-jan", "55656082996")
    assert ws.users[LEAVER]["suspended"] is True
    assert ws.users[LEAVER]["orgUnitPath"] == "/Leavers"


def test_nothing_is_deleted():
    ws = workspace()
    apply(ws)
    assert LEAVER in ws.users
    assert not any(call[0] == "delete_user" for call in ws.calls)


def test_preview_changes_nothing_and_lists_manual_steps():
    ws = workspace()
    steps = plan_offboarding(ws, LEAVER, HANDOVER, "/Leavers")
    lines = plan.run(steps, apply=False, log=lambda line: None)
    assert ws.calls == []
    assert any("MANUAL" in line and "MDM" in line for line in lines)


def test_super_admin_is_refused_without_flag():
    with pytest.raises(ValueError, match="super admin"):
        plan_offboarding(workspace(isAdmin=True), LEAVER, HANDOVER, "/Leavers")


def test_super_admin_allowed_with_flag():
    ws = workspace(isAdmin=True)
    apply(ws, allow_admin=True)
    assert ws.users[LEAVER]["suspended"] is True


def test_already_suspended_is_only_moved():
    ws = workspace(suspended=True)
    apply(ws)
    assert ws.calls[-1] == ("update_user", LEAVER, {"orgUnitPath": "/Leavers"})


def test_without_handover_drive_transfer_becomes_manual():
    ws = workspace()
    steps = plan_offboarding(ws, LEAVER, None, "/Leavers")
    assert any(step.manual and "Drive" in step.description for step in steps)


def test_handover_cannot_be_the_leaver():
    with pytest.raises(ValueError, match="handover"):
        plan_offboarding(workspace(), LEAVER, LEAVER.upper(), "/Leavers")


def test_run_stops_at_first_failure():
    ws = workspace()

    def boom():
        raise RuntimeError("API error")

    steps = plan_offboarding(ws, LEAVER, HANDOVER, "/Leavers")
    steps[1].action = boom
    lines = []
    with pytest.raises(RuntimeError):
        plan.run(steps, apply=True, log=lines.append)
    assert [call[0] for call in ws.calls] == ["sign_out"]
    assert any("FAILED" in line for line in lines)
