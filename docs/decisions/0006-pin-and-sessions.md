# 0006: PIN, lockout and sessions

Date: 2026-12-16 | Status: Accepted | Phase: 1 | Task: T1.4

## Context
Later phases show pay and personal data, so XHR must know who is using it. The agreed rules are a
4-digit PIN, 3 wrong PINs lock the account for 30 minutes, and a session lasts 15 minutes.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| **Session token** A. HttpOnly cookie | JavaScript cannot read it, so a harmful script cannot steal it | The API must allow cookies from the web app (CORS), and both must run on the same site | Tests check the cookie settings and that another website is not allowed |
| B. `localStorage` | Simple | Any harmful script on the page can read and copy the token | Not built |
| **Lock** C. In Valkey (Plan.pdf) | Ends by itself | Our Valkey keeps no data when its container is replaced, so locks would be lost | Not built |
| D. In PostgreSQL, on the user's row | Survives restarts; a row lock makes tries wait for each other | One more write per try | Test: 10 wrong PINs at once give 2 "wrong" and 8 "locked" |
| **Session end** E. 15 minutes after login | Safest on shared computers | An active worker must log in again | Chosen by the project owner |
| F. 15 minutes without activity | More comfortable | Can stay open for hours | Not built |

## Decision
A, D and E. The PIN is stored only as an Argon2id hash (`argon2-cffi`). Valkey holds only a
SHA-256 fingerprint of the session token. Easy PINs (0000, 1234, 4321 and similar) are refused.

## Consequences
- To protect an endpoint, add the parameter `session: VerifiedSession` (`app/api/auth.py`). The
  employee ID always comes from the session.
- Outside `local` and `test`, the cookie needs HTTPS. The web app and the API must share one site,
  for example `xhr.example.com` and `api.example.com`.
- A wrong PIN, an unknown ID and a missing PIN give the same answer. "Locked" does show that an
  account exists.
- HR cannot see or recover a PIN. `make reset-pin` removes it and the worker chooses a new one.

**Known risks, to review before a pilot**
- **ID and phone are weak proof.** A colleague who knows both could register first, or set the PIN
  first after a reset. Consider a one-time code by SMS, or a start code handed out by HR.
- **Anyone can lock a colleague out** with 3 wrong PINs. This comes with the lockout rule.
- **A 4-digit PIN has only 10,000 options.** Someone who steals the database could work PINs out
  even from Argon2 hashes, so database access must be protected well.

## Revisit when
Before any pilot with real data, or when workers say that 15 minutes is too short.
