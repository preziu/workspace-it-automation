"""Create a Google Workspace account for a new starter from a role template.

Preview (default, changes nothing):
    python onboard.py --first-name Anna --last-name Nowak --role customer-support \
        --manager jan.kowalski@example.com --start-date 2027-03-01

Apply:
    python onboard.py ... --apply
"""

from __future__ import annotations

import argparse
import sys

from wsit import plan
from wsit.onboarding import NewStarter, load_templates, plan_onboarding, temporary_password
from wsit.workspace import Workspace, load_env, setting


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Onboard a new starter from a role template")
    parser.add_argument("--first-name", required=True)
    parser.add_argument("--last-name", required=True)
    parser.add_argument("--role", required=True, help="Role template name from the templates file")
    parser.add_argument("--manager", required=True, help="Manager's email")
    parser.add_argument("--start-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--templates", default="config/role-templates.yaml")
    parser.add_argument("--apply", action="store_true", help="Make the changes (default: preview only)")
    args = parser.parse_args(argv)

    load_env()
    templates = load_templates(args.templates)
    person = NewStarter(args.first_name, args.last_name, args.role, args.manager, args.start_date)
    password = temporary_password()
    steps, email = plan_onboarding(Workspace.from_env(), person, templates, setting("GWS_DOMAIN"), password)

    print(f"Onboarding {args.first_name} {args.last_name} as {email}\n")
    plan.run(steps, apply=args.apply)
    if args.apply:
        print(f"\nTemporary password (shown once, share it through a secure channel): {password}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
