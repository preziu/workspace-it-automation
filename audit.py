"""Access audit of a Google Workspace domain, read-only.

Lists super admins, accounts without 2-Step Verification, inactive accounts and
licences held by suspended accounts. Use it as the input for the quarterly
access review.

    python audit.py --inactive-days 90 --csv access-review.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import asdict
from datetime import datetime, timezone

from wsit.audit import Finding, audit_licences, audit_users
from wsit.workspace import Workspace, load_env


def write_csv(findings: list[Finding], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["severity", "check", "email", "detail"])
        writer.writeheader()
        writer.writerows(asdict(f) for f in findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only access audit of a Google Workspace domain")
    parser.add_argument("--inactive-days", type=int, default=90)
    parser.add_argument("--skip-licences", action="store_true", help="Skip the Licensing API check")
    parser.add_argument("--csv", help="Write all findings to a CSV file")
    args = parser.parse_args(argv)

    load_env()
    workspace = Workspace.from_env()
    users = list(workspace.list_users())
    findings = audit_users(users, datetime.now(timezone.utc), args.inactive_days)

    if not args.skip_licences:
        per_sku, licence_findings = audit_licences(workspace.licence_assignments(), users)
        findings += licence_findings
        print("Licences per SKU")
        for sku, count in sorted(per_sku.items()):
            print(f"  {sku:<40} {count}")
        print()

    print(f"Accounts: {len(users)} · Findings: {len(findings)}")
    for f in findings:
        print(f"  [{f.severity.upper():<6}] {f.check:<30} {f.email:<40} {f.detail}")

    if args.csv:
        write_csv(findings, args.csv)
        print(f"\nWrote {len(findings)} findings to {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
