"""Access audit: findings for the quarterly access review and licence clean-up."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable

NEVER_SIGNED_IN = "1970-01-01T00:00:00.000Z"
SEVERITY_ORDER = {"high": 0, "medium": 1, "info": 2}


@dataclass
class Finding:
    severity: str  # high | medium | info
    check: str
    email: str
    detail: str


def parse_time(value: str | None) -> datetime | None:
    if not value or value == NEVER_SIGNED_IN:
        return None
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)


def audit_users(users: Iterable[dict[str, Any]], now: datetime, inactive_days: int = 90) -> list[Finding]:
    findings: list[Finding] = []
    for user in users:
        email = user.get("primaryEmail", "?")
        if user.get("suspended"):
            continue  # suspended accounts are covered by the licence check
        has_2sv = user.get("isEnrolledIn2Sv", False)
        if user.get("isAdmin"):
            findings.append(Finding("info", "super admin", email, "Confirm the role is still needed"))
            if not has_2sv:
                findings.append(Finding("high", "admin without 2SV", email, "Super admin not enrolled in 2-Step Verification"))
        elif not has_2sv:
            findings.append(Finding("medium", "no 2SV", email, "Not enrolled in 2-Step Verification"))

        last_login = parse_time(user.get("lastLoginTime"))
        if last_login is None:
            created = parse_time(user.get("creationTime"))
            age = (now - created).days if created else None
            if age is None or age > 14:
                findings.append(Finding("medium", "never signed in", email,
                                        f"Created {age} days ago, never signed in" if age is not None else "Never signed in"))
        else:
            idle = (now - last_login).days
            if idle > inactive_days:
                findings.append(Finding("medium", "inactive", email, f"Last sign-in {idle} days ago"))
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f.severity], f.check, f.email))


def audit_licences(assignments: Iterable[dict[str, Any]],
                   users: Iterable[dict[str, Any]]) -> tuple[dict[str, int], list[Finding]]:
    """Count licences per SKU and flag licences held by suspended accounts."""
    suspended = {u["primaryEmail"].lower() for u in users if u.get("suspended")}
    per_sku: Counter[str] = Counter()
    findings: list[Finding] = []
    for assignment in assignments:
        sku = assignment.get("skuName") or assignment.get("skuId", "unknown")
        per_sku[sku] += 1
        holder = assignment.get("userId", "").lower()
        if holder in suspended:
            findings.append(Finding("medium", "licence on suspended account", holder,
                                    f"{sku}: reclaim once the retention period allows"))
    return dict(per_sku), findings
