"""In-memory stand-in for wsit.workspace.Workspace, recording every change."""

from __future__ import annotations

from typing import Any


class FakeWorkspace:
    def __init__(self, users: dict[str, dict[str, Any]] | None = None,
                 groups: dict[str, list[str]] | None = None,
                 tokens: dict[str, list[dict[str, Any]]] | None = None,
                 app_passwords: dict[str, list[dict[str, Any]]] | None = None) -> None:
        self.users = users or {}
        self.groups = groups or {}          # email -> list of group emails
        self.tokens = tokens or {}
        self.app_passwords = app_passwords or {}
        self.calls: list[tuple] = []

    def get_user(self, email: str) -> dict[str, Any]:
        return self.users[email]

    def user_exists(self, email: str) -> bool:
        return email in self.users

    def create_user(self, body: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(("create_user", body["primaryEmail"]))
        self.users[body["primaryEmail"]] = {"id": "new", **body}
        return self.users[body["primaryEmail"]]

    def update_user(self, email: str, body: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(("update_user", email, body))
        self.users[email].update(body)
        return self.users[email]

    def sign_out(self, email: str) -> None:
        self.calls.append(("sign_out", email))

    def list_tokens(self, email: str) -> list[dict[str, Any]]:
        return self.tokens.get(email, [])

    def delete_token(self, email: str, client_id: str) -> None:
        self.calls.append(("delete_token", email, client_id))

    def list_app_passwords(self, email: str) -> list[dict[str, Any]]:
        return self.app_passwords.get(email, [])

    def delete_app_password(self, email: str, code_id: int) -> None:
        self.calls.append(("delete_app_password", email, code_id))

    def invalidate_backup_codes(self, email: str) -> None:
        self.calls.append(("invalidate_backup_codes", email))

    def list_groups(self, email: str) -> list[dict[str, Any]]:
        return [{"email": g} for g in self.groups.get(email, [])]

    def add_to_group(self, group: str, email: str, role: str = "MEMBER") -> None:
        self.calls.append(("add_to_group", group, email))

    def remove_from_group(self, group: str, email: str) -> None:
        self.calls.append(("remove_from_group", group, email))

    def drive_application_id(self) -> str:
        return "55656082996"

    def transfer_drive(self, from_user_id: str, to_user_id: str, application_id: str) -> dict[str, Any]:
        self.calls.append(("transfer_drive", from_user_id, to_user_id, application_id))
        return {"id": "transfer-1"}
