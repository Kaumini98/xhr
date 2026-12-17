# 0008: Append-only audit log

Date: 2026-12-16 | Status: Accepted | Phase: 1 | Task: T1.8

## Context
XHR must be able to show who did what with an account, and when. Nobody may quietly change that
history, and it must not become a new place where personal data leaks.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| **A. Trigger in the database** | Refuses changes from every user, also a superuser; a few lines in the migration | Someone with the database password can switch it off on purpose | Test P1-I4: `UPDATE`, `DELETE` and `TRUNCATE` fail and the rows stay |
| B. Database role that may only insert | Also stops someone who controls the app | Needs a second user and password, and changes to Compose, `.env` and CI. No effect today: the app logs in as a superuser, and superusers ignore permissions | Not built. PostgreSQL's documented behaviour, not measured here |
| C. Only a rule in our code | Nothing to build | One bug or manual command removes history | Not built |

## Decision
A. Each row has the time, the actor (`worker` or `admin`), the employee ID, the action and the
outcome. All writes go through `record` in `app/core/audit.py`.

## Consequences
- A change and its audit row are saved together. If the row cannot be saved, the change is undone.
  Logout is the exception: the session ends first, so a worker can always log out.
- Only the ID of a real employee is saved, because people may type a phone number or name as ID.
  The other text columns accept only small letters and `_`.
- The third wrong PIN gives two rows: `lockout` and `login` with the outcome `locked`.
- Not written: requests refused by the rate limit (429) or the input check (422), logout when
  nobody is logged in, a lock that ends by itself, lookup and chat.
- A new action needs one more name in `Action`, but no migration.
- `alembic downgrade` below 0003 deletes the history. Never do that with real data.

**Known limits, to review before a pilot**
- **Add option B.** Done in T2.6 ([decision 0011](0011-access-control.md)): the API may only add rows.
  The original note: Phase 2 may need a normal (not superuser) database user anyway, because
  superusers also ignore row-level security.
- **`admin` does not say which admin.** That needs the staff accounts.
- **Rows are never deleted.** Someone must decide how long to keep them.
- **"Delete my data" (P7-P1)** asks for an anonymised audit record, but these rows cannot be edited.

## Revisit when
Staff accounts are built, or before any pilot with real data.
