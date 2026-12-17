# 0003: Licences outside MIT, Apache-2.0 and BSD

Date: 2026-12-15 | Status: Accepted | Phase: 0 | Task: T0.2, T0.4, T0.5

Evidence of approval: senior's written reply, 15 Dec. It accepts the licences in this record and
the switch from `redis:7` to Valkey. That reply does not cover
shipping `certifi` and `cffi` with the app: decided by Kaumini (developer), 17 Dec 2026, to be
reviewed by the senior at the gate.

## Context
The project rule allows only MIT, Apache-2.0 and BSD. Every package we chose directly follows
it, but some of those packages bring in others with different licences. The test browser and
the Redis image also fall outside the list. This is a developer's summary, not legal advice.

**What we found** (installed packages checked on 2026-12-15)

| Licence | What | Comes from | Ships with the app? |
| --- | --- | --- | --- |
| ISC | 11 npm packages, e.g. `semver`, `picocolors`, `flatted` | ESLint, Vite, jsdom, React plugin | No, tools only |
| BlueOak-1.0.0 | 3 npm packages: `minimatch`, `lru-cache` 11, `@isaacs/nonrecursive-glob-match` | ESLint, jsdom | No, tools only |
| CC-BY-4.0 | `caniuse-lite` (browser data) | React plugin for Vite | No, tools only |
| MPL-2.0 | `certifi` (ships since 2026-12-16, T1.1) | httpx, testcontainers | **Yes**, in the API image |
| MIT-0 | `cffi` (added 2026-12-16, T1.4) | argon2-cffi | **Yes**, in the API image |
| MPL-2.0 | `pathspec` | mypy | No, tools only |
| PSF-2.0 | `distlib` | pre-commit | No, tools only |
| PSF-2.0 | `typing_extensions` | FastAPI, Pydantic | **Yes**, in the API image |
| MIT and PSF-2.0 | `greenlet` (added 2026-12-16, T1.2) | SQLAlchemy | **Yes**, in the API image |
| Mostly BSD (Chromium), LGPL (FFmpeg) | Playwright's test browser | Playwright download | No, tests only |
| RSALv2 or SSPLv1, not BSD | `redis:7` image, version 7.4.12 (replaced on 2026-12-16) | Docker Compose | **Yes**, runs as a service |

Redis changed its licence from version 7.4. The `redis` Python package is separate, and is MIT.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. Keep the strict list, no exceptions | Simplest rule | We would have to replace ESLint, jsdom, the React plugin, mypy, pre-commit, httpx, Pydantic and FastAPI | Dependency trees (`npm ls`, `uv tree`) show each of these brings in a listed package |
| B. Allow ISC, BlueOak-1.0.0 and PSF-2.0 anywhere; allow CC-BY-4.0, MPL-2.0 and the Playwright browser for tools and tests only; decide Redis separately | Keeps our tools; stricter for what we ship | Someone must check licences when packages change | Of 231 installed npm packages, 216 are on the list and 15 are not. All 15 are tools. `typing_extensions` is the only exception found in the API's runtime packages |
| C. Allow any open-source licence | No checking | Could let in licences with duties the company does not want, such as GPL | Not measured. Goes against the reason for the rule |

**Redis image**

| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| R1. Keep `redis:7` | No work | Licence is not on the list, and limits offering Redis to others as a service | Image reports version 7.4.12; P0-I2 passes |
| R2. Switch to Valkey | BSD licence; Plan.pdf already accepts it | Image and tests must be changed and checked | Tried on 2026-12-16 with `valkey/valkey:8.1.13` (BSD-3-Clause): P0-I2 and all 55 tests pass, with no change to the API code |
| R3. Pin Redis 7.2 | BSD licence; same product | Older version that will stop getting fixes | Not tried |

## Decision
Option B for packages and the test browser, and R2 (Valkey) for the Redis image. The switch was
made on 2026-12-16, pinned to `valkey/valkey:8.1.13`.

Two exceptions, decided by Kaumini (developer), 17 Dec 2026, to be reviewed by the senior at the
gate: `certifi` (MPL-2.0) and `cffi` (MIT-0) may ship with the app. They cover these two packages only, not every package with these licences.

## Consequences
- The service name, `REDIS_*` settings and Python `redis` client keep their names, because
  Valkey speaks the same protocol.
- Easier: we keep the standard tools and have a written rule for new packages.
- Harder: each new package needs its indirect licences checked too.
- `certifi` ships because `httpx` is a runtime package since T1.1. We use it unchanged.
- `cffi` ships because `argon2-cffi` (MIT, for PIN hashes) needs it since T1.4. MIT-0 is MIT
  without the duty to include the licence text.

## Revisit when
A new licence appears, a tools-only package starts to ship with the app, or the company gives
its own licence list.
