# Setup

The tools call the Google Workspace Admin SDK as a service account that impersonates an admin account (domain-wide delegation). Setting it up takes about 20 minutes and needs a super admin once.

## 1. Google Cloud project and APIs

1. Create a dedicated Google Cloud project, for example `it-automation`.
2. Enable two APIs: **Admin SDK API** (Directory and Data Transfer) and **Enterprise License Manager API** (licences).

## 2. Service account

1. In the project, create a service account, for example `workspace-it-automation`.
2. Create a JSON key and store it outside the repository, readable only by you. If your organisation blocks key creation, run the tools from an environment with keyless credentials instead.
3. Note the service account's **client ID** (a long number).

## 3. Domain-wide delegation

In the Admin console: **Security → Access and data control → API controls → Manage domain-wide delegation → Add new**. Paste the client ID and these scopes, comma-separated:

```text
https://www.googleapis.com/auth/admin.directory.user,
https://www.googleapis.com/auth/admin.directory.user.security,
https://www.googleapis.com/auth/admin.directory.group.readonly,
https://www.googleapis.com/auth/admin.directory.group.member,
https://www.googleapis.com/auth/admin.datatransfer,
https://www.googleapis.com/auth/apps.licensing
```

Running only the audit? The read-only scopes `admin.directory.user.readonly` and `apps.licensing` are enough, with the matching change in `wsit/workspace.py`.

## 4. Admin account to impersonate

Do not impersonate a super admin. Create a dedicated account, for example `it-automation@yourdomain`, with a **custom admin role** limited to:

- managing users (create, update, sign out, security settings),
- managing group membership,
- data transfer,
- reading licences.

Turn on 2-Step Verification for it and keep its password in the team's password manager. Delegated calls are logged under this account in the Admin console audit log, which keeps automated changes easy to tell apart from manual ones.

## 5. Settings

Copy `.env.example` to `.env`:

| Setting | Example | Where to find it |
|---|---|---|
| `GWS_SERVICE_ACCOUNT_FILE` | `/Users/you/keys/it-automation.json` | The key from step 2 |
| `GWS_ADMIN_SUBJECT` | `it-automation@example.com` | The account from step 4 |
| `GWS_DOMAIN` | `example.com` | Primary domain, used for new addresses |
| `GWS_CUSTOMER_ID` | `C01abcd23` | Admin console → Account → Account settings |
| `GWS_LEAVERS_OU` | `/Leavers` | Create this organisational unit first; restrict its services as needed |

## 6. First run

1. `python audit.py`: read-only; confirms credentials, scopes and the customer ID.
2. Create a test account in a test organisational unit and run `offboard.py` on it, first as a preview, then with `--apply`.
3. Check the Admin console audit log: every change should appear under the automation account.
