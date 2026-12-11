"""Onboarding: create a Google Workspace account from a role template."""

from __future__ import annotations

import re
import secrets
import unicodedata
from dataclasses import dataclass
from functools import partial
from typing import Any

import yaml

from wsit.plan import Step

# Letters that Unicode normalisation does not split into a base letter and an accent.
SPECIAL_LETTERS = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "ß": "ss", "đ": "d", "Đ": "D"})


@dataclass
class NewStarter:
    first_name: str
    last_name: str
    role: str
    manager_email: str
    start_date: str


def ascii_slug(text: str) -> str:
    """'Przemysław' -> 'przemyslaw', 'Anna-Maria Nowak' -> 'anna-maria-nowak'."""
    text = text.translate(SPECIAL_LETTERS)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9-]+", "-", text.strip().lower())
    return text.strip("-")


def primary_email(first_name: str, last_name: str, domain: str) -> str:
    return f"{ascii_slug(first_name)}.{ascii_slug(last_name)}@{domain}"


def load_templates(path: str) -> dict[str, dict[str, Any]]:
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    roles = data.get("roles") or {}
    for name, template in roles.items():
        if not template.get("org_unit"):
            raise ValueError(f"Role template '{name}' has no org_unit.")
    return roles


def temporary_password() -> str:
    return secrets.token_urlsafe(18)


def plan_onboarding(workspace: Any, person: NewStarter, templates: dict[str, dict[str, Any]],
                    domain: str, password: str | None = None) -> tuple[list[Step], str]:
    """Return the steps to onboard a person and the account's email address."""
    if person.role not in templates:
        known = ", ".join(sorted(templates)) or "none"
        raise ValueError(f"Unknown role '{person.role}'. Known roles: {known}.")
    template = templates[person.role]
    email = primary_email(person.first_name, person.last_name, domain)
    if workspace.user_exists(email):
        raise ValueError(f"{email} already exists. Choose another address and create the account by hand.")

    body = {
        "primaryEmail": email,
        "name": {"givenName": person.first_name.strip(), "familyName": person.last_name.strip()},
        "password": password or temporary_password(),
        "changePasswordAtNextLogin": True,
        "orgUnitPath": template["org_unit"],
    }
    steps = [Step(f"Create {email} in {template['org_unit']} (password change required at first sign-in)",
                  partial(workspace.create_user, body))]
    for group in template.get("groups", []):
        steps.append(Step(f"Add {email} to {group}", partial(workspace.add_to_group, group, email)))
    for tool in template.get("saas", []):
        steps.append(Step(f"Give access to {tool} (through SSO group where available)"))
    if template.get("device"):
        steps.append(Step(f"Prepare {template['device']}, enrol it in MDM, ready by {person.start_date}"))
    steps.append(Step(f"Send the first sign-in instructions to {person.manager_email} through a secure channel"))
    return steps, email
