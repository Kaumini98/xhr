# 0005: Registration rules and the order of the checks

Date: 2026-12-16 | Status: Accepted | Phase: 1 | Task: T1.3

Evidence of approval: the senior's confirmation on 2026-12-16, reported by Kaumini98. It covers
two points: if two employees share a phone in the HR records, only the first can register; and
Employee IDs use capital letters, digits, `.`, `_` and `-`.

## Context
A worker opens an account with an Employee ID and the phone number HR has for them. Anyone can
reach the registration page, so error messages must help the worker without telling a stranger
too much. Two requests at the same moment must never create two accounts.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. Check "already registered" before the phone match (change plan of 12 Dec) | Short path for returning workers | A stranger with any phone number can find out who is registered | Follows from the order; not built |
| B. Check the phone match first | Only someone with the right phone learns that an account exists | A worker with a changed phone sees "does not match" even if already registered | Test: a wrong phone gives the same message before and after registration |
| C. Look for a duplicate, then insert | Easy to read | Two requests can both find nothing; the loser gets a database error, and PostgreSQL writes the phone number in its log | Not built |
| D. `INSERT ... ON CONFLICT DO NOTHING`, then find out why nothing was inserted | The database decides; no error and no phone number in its log | One more query when refused | P1-I7: 5 requests at once give one 201 and four 409 |

## Decision
B and D. The order is: the phone is written correctly, the ID exists, the phone matches HR, the
ID is not registered, the phone is not used by another account.

## Consequences
- Two employees who share one phone in the HR records cannot both register. The second one is
  told that the number is linked to another account, and HR must give them their own number.
- An employee with no phone in the HR records cannot register until HR adds one.
- Employee IDs are compared in capital letters, so HR must store them in capitals. They may
  contain only letters, digits, `.`, `_` and `-`.
- Watch: until T1.7 adds a strict rate limit, someone could try many IDs and read names. The
  system must stay on development machines with fake data until then.

## Revisit when
HR reports that many workers share a phone, or the Employee ID format changes.
