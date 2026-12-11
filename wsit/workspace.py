"""Thin wrapper around the Google Workspace Admin SDK.

Only the calls the tools need, each one line of API usage, so the code is easy
to review and to replace with a fake in tests.

Authentication: a service account with domain-wide delegation, acting as an
admin account with the narrowest admin role that allows these calls.
See docs/setup.md.
"""

from __future__ import annotations

import os
from typing import Any, Iterator

SCOPES = [
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.user.security",
    "https://www.googleapis.com/auth/admin.directory.group.readonly",
    "https://www.googleapis.com/auth/admin.directory.group.member",
    "https://www.googleapis.com/auth/admin.datatransfer",
    "https://www.googleapis.com/auth/apps.licensing",
]

DRIVE_APPLICATION_NAME = "Drive and Docs"


def load_env(path: str = ".env") -> None:
    """Load KEY=VALUE lines from a .env file. Variables already set win."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def setting(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"Missing setting {name}. Copy .env.example to .env and fill it in.")
    return value


def _paginate(collection: Any, items_key: str, method: str = "list", **kwargs: Any) -> Iterator[dict[str, Any]]:
    """Follow pageToken pagination using the client's <method>_next helper."""
    request = getattr(collection, method)(**kwargs)
    next_page = getattr(collection, f"{method}_next")
    while request is not None:
        response = request.execute()
        yield from response.get(items_key, [])
        request = next_page(request, response)


class Workspace:
    def __init__(self, directory: Any, datatransfer: Any = None, licensing: Any = None,
                 customer_id: str = "my_customer") -> None:
        self.directory = directory
        self.datatransfer = datatransfer
        self.licensing = licensing
        self.customer_id = customer_id

    @classmethod
    def from_env(cls) -> "Workspace":
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        load_env()
        credentials = service_account.Credentials.from_service_account_file(
            setting("GWS_SERVICE_ACCOUNT_FILE"), scopes=SCOPES, subject=setting("GWS_ADMIN_SUBJECT")
        )
        return cls(
            directory=build("admin", "directory_v1", credentials=credentials, cache_discovery=False),
            datatransfer=build("admin", "datatransfer_v1", credentials=credentials, cache_discovery=False),
            licensing=build("licensing", "v1", credentials=credentials, cache_discovery=False),
            customer_id=os.environ.get("GWS_CUSTOMER_ID", "my_customer"),
        )

    # Users
    def get_user(self, email: str) -> dict[str, Any]:
        return self.directory.users().get(userKey=email).execute()

    def user_exists(self, email: str) -> bool:
        from googleapiclient.errors import HttpError

        try:
            self.get_user(email)
            return True
        except HttpError as error:
            if error.resp.status == 404:
                return False
            raise

    def create_user(self, body: dict[str, Any]) -> dict[str, Any]:
        return self.directory.users().insert(body=body).execute()

    def update_user(self, email: str, body: dict[str, Any]) -> dict[str, Any]:
        return self.directory.users().update(userKey=email, body=body).execute()

    def list_users(self) -> Iterator[dict[str, Any]]:
        return _paginate(self.directory.users(), "users", customer=self.customer_id, maxResults=500)

    # Sessions and credentials
    def sign_out(self, email: str) -> None:
        self.directory.users().signOut(userKey=email).execute()

    def list_tokens(self, email: str) -> list[dict[str, Any]]:
        return self.directory.tokens().list(userKey=email).execute().get("items", [])

    def delete_token(self, email: str, client_id: str) -> None:
        self.directory.tokens().delete(userKey=email, clientId=client_id).execute()

    def list_app_passwords(self, email: str) -> list[dict[str, Any]]:
        return self.directory.asps().list(userKey=email).execute().get("items", [])

    def delete_app_password(self, email: str, code_id: int) -> None:
        self.directory.asps().delete(userKey=email, codeId=code_id).execute()

    def invalidate_backup_codes(self, email: str) -> None:
        self.directory.verificationCodes().invalidate(userKey=email).execute()

    # Groups
    def list_groups(self, email: str) -> list[dict[str, Any]]:
        return list(_paginate(self.directory.groups(), "groups", userKey=email))

    def add_to_group(self, group: str, email: str, role: str = "MEMBER") -> None:
        self.directory.members().insert(groupKey=group, body={"email": email, "role": role}).execute()

    def remove_from_group(self, group: str, email: str) -> None:
        self.directory.members().delete(groupKey=group, memberKey=email).execute()

    # Data transfer
    def drive_application_id(self) -> str:
        for app in _paginate(self.datatransfer.applications(), "applications", customerId=self.customer_id):
            if app.get("name") == DRIVE_APPLICATION_NAME:
                return str(app["id"])
        raise RuntimeError(f'Application "{DRIVE_APPLICATION_NAME}" not found in the Data Transfer API.')

    def transfer_drive(self, from_user_id: str, to_user_id: str, application_id: str) -> dict[str, Any]:
        body = {
            "oldOwnerUserId": from_user_id,
            "newOwnerUserId": to_user_id,
            "applicationDataTransfers": [{
                "applicationId": application_id,
                "applicationTransferParams": [{"key": "PRIVACY_LEVEL", "value": ["PRIVATE", "SHARED"]}],
            }],
        }
        return self.datatransfer.transfers().insert(body=body).execute()

    # Licences
    def licence_assignments(self, product_id: str = "Google-Apps") -> list[dict[str, Any]]:
        return list(_paginate(self.licensing.licenseAssignments(), "items", method="listForProduct",
                              productId=product_id, customerId=self.customer_id))
