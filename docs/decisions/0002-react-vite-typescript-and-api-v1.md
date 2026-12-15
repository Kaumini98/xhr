# 0002: React + Vite + TypeScript, and API versioning under /api/v1

Date: 2026-12-15 | Status: Accepted | Phase: 0 | Task: T0.3, T0.4

Evidence of approval: based on the senior's written reply, 15 Dec, confirming "React web app +
REST API".

## Context
The web app (decision [0001](0001-remove-whatsapp-move-to-web-app.md)) needs a frontend
toolset that can serve both the worker chat and the staff pages. The API also needs a rule
for changing later without breaking the web app. Packages must be MIT, Apache-2.0 or BSD.

## Options considered
**Frontend**

| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. React + Vite + TypeScript | Good fit for a live chat page; types catch mistakes early; React is already the plan's accepted alternative for the staff console | A second language and toolset beside Python | Built in PR #6: 2 direct runtime packages (react, react-dom), all 19 direct packages MIT or Apache-2.0, 8 Vitest tests run in about 1.2 s locally |
| B. FastAPI + HTMX (the plan's staff console default) | Python only, no Node.js | Chat states (sending, error, retry) need more server work | Not tried. Judged from the plan, not measured |
| C. Next.js | Server rendering and routing included | Adds a second server beside FastAPI that we do not need | Not tried. Judged, not measured |

**API versioning**

| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. Version in the path, `/api/v1` | Easy to see in the browser, logs and `/docs`; v2 can run beside v1 | Longer addresses | Built in PR #5: one router prefix in `app/api/v1.py`, used by the web app and P0-U1 |
| B. No version | Shortest | A breaking change breaks every client at once | Not tried |
| C. Version in a header | Clean addresses | Easy to forget and harder to test by hand | Not tried |

## Decision
React + Vite + TypeScript in `web/`, and every business endpoint under `/api/v1`.

## Consequences
- Easier: worker and staff pages can share components, and the API can gain a v2 safely.
- Harder: developers need Node.js 22 as well as Python.
- Watch: Vite stays on 7.3.8, because Vite 8 needs `lightningcss` (MPL-2.0). TypeScript
  stays on 6.0.3, because the lint tool does not support 7 yet.
- `/health` stays outside `/api/v1`, because it is for monitoring, not for the web app's features.

## Revisit when
Vite 7 stops getting security fixes, decision 0003 allows MPL-2.0, or a breaking API change is needed.
