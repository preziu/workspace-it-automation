# Workspace IT Automation

![tests](https://github.com/preziu/workspace-it-automation/actions/workflows/tests.yml/badge.svg)

Python tools that automate the identity side of joiners and leavers in **Google Workspace**, plus a read-only access audit, written for a small IT team that wants repeatable, reviewable changes instead of clicking through the Admin console.

| Tool | What it does |
|---|---|
| `onboard.py` | Creates an account from a **role template**: organisational unit, groups, forced password change; lists the manual steps (SaaS access, device, MDM enrolment) |
| `offboard.py` | Removes a leaver's access **in a safe order**: ends sessions, revokes third-party app tokens and app passwords, invalidates backup codes, removes groups, transfers Drive files, suspends and moves the account |
| `audit.py` | **Read-only** access review: super admins, accounts without 2-Step Verification, inactive and never-used accounts, licences held by suspended accounts |

The [policies](policies/) folder has the device standard and BYOD policy these tools assume.

## Safety model

Changing other people's access deserves more care than speed:

- **Preview by default.** Every tool prints its plan and changes nothing unless run with `--apply`.
- **Nothing is deleted.** Leavers are suspended and moved to a leavers' organisational unit; deletion follows the retention policy and stays a human decision.
- **Stops at the first failure** and says which step failed, so a half-finished run is easy to resume.
- **Guards:** a super admin cannot be offboarded without `--allow-admin`; an existing address is never overwritten; the handover person cannot be the leaver.
- **Manual steps are part of the plan.** The printed plan is the complete checklist, ready to paste into the request as an internal note.
- **Least privilege.** A service account with domain-wide delegation impersonates a dedicated admin with a narrow custom role and only the scopes listed in [docs/setup.md](docs/setup.md).

## Example: offboarding preview

```text
$ python offboard.py --email anna.nowak@example.com --handover jan.kowalski@example.com
Offboarding anna.nowak@example.com

[01] PLAN    Sign anna.nowak@example.com out of all web and device sessions
[02] PLAN    Revoke third-party app access: Calendar sync app
[03] PLAN    Delete app password 'Old mail client'
[04] PLAN    Invalidate 2-Step Verification backup codes
[05] PLAN    Remove from group all-staff@example.com
[06] PLAN    Remove from group support-team@example.com
[07] PLAN    Transfer Drive files to jan.kowalski@example.com
[08] PLAN    Suspend anna.nowak@example.com and move to /Leavers
[09] MANUAL  Lock the leaver's devices in MDM; wipe them after they are returned and checked
[10] MANUAL  Deactivate accounts in tools outside Google SSO (check the SaaS inventory)
[11] MANUAL  Reclaim paid SaaS licences and record them
[12] MANUAL  Update the asset inventory
[13] MANUAL  Confirm completion to the manager and resolve the request
Preview only. Nothing was changed. Run again with --apply to make these changes.
```

Sessions and credentials go first, so nothing can be used while the rest runs. Files move before the account is suspended.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # see docs/setup.md for every value

python audit.py --csv access-review.csv                       # read-only, safe first run
python onboard.py --first-name Anna --last-name Nowak --role customer-support \
    --manager jan.kowalski@example.com --start-date 2027-03-01   # preview
python offboard.py --email anna.nowak@example.com --handover jan.kowalski@example.com  # preview
```

Add `--apply` only after reading the preview. Try both on a test account in a test organisational unit first.

## Role templates

[config/role-templates.yaml](config/role-templates.yaml) holds one bundle of access per job family: organisational unit, groups, SaaS tools and device type. New accounts get access through groups, so removing a person from a group or suspending the account removes access everywhere at once.

## Structure

```text
onboard.py, offboard.py, audit.py   command-line tools
wsit/plan.py                        preview/apply engine shared by the tools
wsit/workspace.py                   thin wrapper around the Admin SDK (one line per API call)
wsit/onboarding.py                  account naming, role templates, onboarding plan
wsit/offboarding.py                 offboarding plan and its order
wsit/audit.py                       audit checks
tests/                              tests with an in-memory fake, no network needed
docs/setup.md                       service account, delegation, scopes, admin role
policies/                           device standard, BYOD policy
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests run against an in-memory fake of the Workspace API, locally and in GitHub Actions on every push. They cover the order of offboarding steps, the guards, preview mode, account naming (including Polish characters) and every audit check.

## Related

[jsm-service-desk-blueprint](https://github.com/preziu/jsm-service-desk-blueprint): the service desk process these tools plug into (joiner, mover and leaver requests, checklists, access reviews).

## Author

Przemysław Ferkaluk, IT Operations & Technical Support Manager. [LinkedIn](https://www.linkedin.com/in/przemys%C5%82aw-ferkaluk-211904328/)

## License

[MIT](LICENSE)
