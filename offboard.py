"""Remove a leaver's Google Workspace access, in order, without deleting any data.

Preview (default, changes nothing):
    python offboard.py --email anna.nowak@example.com --handover jan.kowalski@example.com

Apply, at the end of the last working day:
    python offboard.py --email anna.nowak@example.com --handover jan.kowalski@example.com --apply

The printed log is meant to be pasted into the Leaver request as an internal note.
"""

from __future__ import annotations

import argparse
import os
import sys

from wsit import plan
from wsit.offboarding import plan_offboarding
from wsit.workspace import Workspace, load_env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offboard a leaver from Google Workspace")
    parser.add_argument("--email", required=True, help="Leaver's email")
    parser.add_argument("--handover", help="Who receives the leaver's Drive files")
    parser.add_argument("--leavers-ou", default=None, help="Organisational unit for leavers (default: GWS_LEAVERS_OU)")
    parser.add_argument("--allow-admin", action="store_true", help="Allow offboarding a super admin")
    parser.add_argument("--apply", action="store_true", help="Make the changes (default: preview only)")
    args = parser.parse_args(argv)

    load_env()
    leavers_ou = args.leavers_ou or os.environ.get("GWS_LEAVERS_OU", "/Leavers")
    steps = plan_offboarding(Workspace.from_env(), args.email, args.handover, leavers_ou, args.allow_admin)

    print(f"Offboarding {args.email}\n")
    plan.run(steps, apply=args.apply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
