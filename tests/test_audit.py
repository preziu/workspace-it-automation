from datetime import datetime, timezone

from wsit.audit import audit_licences, audit_users, parse_time

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def user(email, **fields):
    base = {
        "primaryEmail": email,
        "isEnrolledIn2Sv": True,
        "isAdmin": False,
        "suspended": False,
        "lastLoginTime": "2026-11-30T08:00:00.000Z",
        "creationTime": "2024-01-10T08:00:00.000Z",
    }
    return {**base, **fields}


def checks(findings):
    return {(f.check, f.email) for f in findings}


def test_parse_time_treats_epoch_as_never():
    assert parse_time("1970-01-01T00:00:00.000Z") is None
    assert parse_time("2026-11-30T08:00:00.000Z").day == 30


def test_healthy_user_has_no_findings():
    assert audit_users([user("ok@example.com")], NOW) == []


def test_admin_without_2sv_is_high_and_listed_for_review():
    findings = audit_users([user("root@example.com", isAdmin=True, isEnrolledIn2Sv=False)], NOW)
    assert ("admin without 2SV", "root@example.com") in checks(findings)
    assert ("super admin", "root@example.com") in checks(findings)
    assert findings[0].severity == "high"


def test_user_without_2sv():
    assert ("no 2SV", "a@example.com") in checks(audit_users([user("a@example.com", isEnrolledIn2Sv=False)], NOW))


def test_inactive_user():
    findings = audit_users([user("old@example.com", lastLoginTime="2026-06-01T08:00:00.000Z")], NOW, 90)
    assert ("inactive", "old@example.com") in checks(findings)


def test_never_signed_in_ignored_for_brand_new_accounts():
    new = user("new@example.com", lastLoginTime="1970-01-01T00:00:00.000Z", creationTime="2026-11-28T08:00:00.000Z")
    stale = user("stale@example.com", lastLoginTime="1970-01-01T00:00:00.000Z", creationTime="2026-09-01T08:00:00.000Z")
    found = checks(audit_users([new, stale], NOW))
    assert ("never signed in", "stale@example.com") in found
    assert ("never signed in", "new@example.com") not in found


def test_suspended_users_are_skipped_in_user_checks():
    assert audit_users([user("gone@example.com", suspended=True, isEnrolledIn2Sv=False)], NOW) == []


def test_licences_per_sku_and_on_suspended_accounts():
    users = [user("a@example.com"), user("gone@example.com", suspended=True)]
    assignments = [
        {"userId": "a@example.com", "skuName": "Google Workspace Business Standard"},
        {"userId": "Gone@example.com", "skuName": "Google Workspace Business Standard"},
    ]
    per_sku, findings = audit_licences(assignments, users)
    assert per_sku == {"Google Workspace Business Standard": 2}
    assert checks(findings) == {("licence on suspended account", "gone@example.com")}
