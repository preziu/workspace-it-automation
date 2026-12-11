"""Offboarding: remove a leaver's access in the right order, without deleting data."""

from __future__ import annotations

from functools import partial
from typing import Any

from wsit.plan import Step

MANUAL_STEPS = [
    "Lock the leaver's devices in MDM; wipe them after they are returned and checked",
    "Deactivate accounts in tools outside Google SSO (check the SaaS inventory)",
    "Reclaim paid SaaS licences and record them",
    "Update the asset inventory",
    "Confirm completion to the manager and resolve the request",
]


def plan_offboarding(workspace: Any, email: str, handover_email: str | None, leavers_ou: str,
                     allow_admin: bool = False) -> list[Step]:
    """Return the offboarding steps for one leaver.

    Order matters: end sessions and remove credentials first, so nothing can be
    used while the rest runs; transfer files before the account is suspended;
    suspend last. Nothing is deleted: deletion follows the retention policy.
    """
    user = workspace.get_user(email)
    if user.get("isAdmin") and not allow_admin:
        raise ValueError(f"{email} is a super admin. Remove the admin role by hand first, "
                         "or run with --allow-admin after a second person has checked.")
    if handover_email and handover_email.lower() == email.lower():
        raise ValueError("The handover person cannot be the leaver.")

    steps = [Step(f"Sign {email} out of all web and device sessions", partial(workspace.sign_out, email))]

    for token in workspace.list_tokens(email):
        name = token.get("displayText") or token["clientId"]
        steps.append(Step(f"Revoke third-party app access: {name}",
                          partial(workspace.delete_token, email, token["clientId"])))

    for app_password in workspace.list_app_passwords(email):
        steps.append(Step(f"Delete app password '{app_password.get('name', app_password['codeId'])}'",
                          partial(workspace.delete_app_password, email, app_password["codeId"])))

    steps.append(Step("Invalidate 2-Step Verification backup codes",
                      partial(workspace.invalidate_backup_codes, email)))

    for group in workspace.list_groups(email):
        steps.append(Step(f"Remove from group {group['email']}",
                          partial(workspace.remove_from_group, group["email"], email)))

    if handover_email:
        handover = workspace.get_user(handover_email)
        application_id = workspace.drive_application_id()
        steps.append(Step(f"Transfer Drive files to {handover_email}",
                          partial(workspace.transfer_drive, user["id"], handover["id"], application_id)))
    else:
        steps.append(Step("Decide who receives the leaver's Drive files (no handover person given)"))

    if user.get("suspended"):
        steps.append(Step(f"Move to {leavers_ou} (already suspended)",
                          partial(workspace.update_user, email, {"orgUnitPath": leavers_ou})))
    else:
        steps.append(Step(f"Suspend {email} and move to {leavers_ou}",
                          partial(workspace.update_user, email, {"suspended": True, "orgUnitPath": leavers_ou})))

    steps.extend(Step(text) for text in MANUAL_STEPS)
    return steps
