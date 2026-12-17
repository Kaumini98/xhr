XHR web version: change plan for all phases
Dec 12, 2026 · kaumini · updated Dec 17, 2026

## Agreements with the senior (recorded 2026-12-16)

This section wins over everything below it, and over Phases.pdf and Plan.pdf.
On 17 Dec 2026 the senior brought back language handling, reported by Kaumini. "Four languages" below
replaces the "English only" agreement of 16 Dec
([decision 0009](../decisions/0009-languages.md)).

**Schedule: the whole project in 3 weeks**

| Week | Work |
| --- | --- |
| 1 | Phases 1 and 2 |
| 2 | Phases 3 and 4 |
| 3 | Phases 5, 6 and 7, then handover |

The "days" and "Est." figures below are the original estimates, kept for reference only.

**Way of working**
- One pull request per phase (Phase 1 uses the branch `phase-1/identity`).
- One gate review per week, instead of one per phase.
- Eval sets have 20 items each. Pass marks stay as percentages.
- One user test, at the end. It replaces the separate user tests in Phases 4, 5 and 7.
- All automatic tests and privacy checks stay.

**Four languages**
- XHR replies in Sinhala, Tamil, English or Singlish, to match the worker. T1.5 is back.
- P1-U3 is back: the detector is right on at least 36 of 40 labelled messages (90%), 10 per language.
- T1.10 and P1-V1 use 20 messages, 5 per language. Pass marks: the reply is in the right language in
  at least 17 of 20, and XHR stays on topic and invents no pay data in at least 17 of 20.
- The web pages stay in English. Voice stays removed.

**Registration and access**
- The worker sets a PIN after registration (T1.4 as planned).
- The lookup shows name, company and section only. There is one company with several sections.
- The phone number must match HR records and must not be used by another account.
- Registration checks run in this order: the ID exists, the phone matches HR records, the ID is
  not registered, the phone is not used ([decision 0005](../decisions/0005-registration-rules.md)).
  This replaces the order in "Registration" below.
- Staff accounts (supervisor, HR officer, committee member, manager) are created by an admin.

**Language model (LLM)**
- DeepSeek, for development only and with synthetic data only
  ([decision 0004](../decisions/0004-deepseek-for-development.md)).
- All calls go through the `LLMClient` wrapper, so settings can change the provider.
- The choice must be reviewed before any pilot with real data.

The text below is the plan of Dec 12, with the lines that disagreed with this section corrected.

Summary
XHR becomes a browser-based HR assistant: a React web app talking to a FastAPI REST backend, with WhatsApp and voice removed. About 80% of the original plan carries over unchanged, because the HR tools, policy search, workflows, grievances and analytics do not depend on the channel.
What changes
The WhatsApp channel (webhook, signature check, simulator, Meta setup, buttons, templates) is replaced by a React web app and a versioned REST API (/api/v1).
Voice in and voice out are removed from Phase 7.
Identity changes from "WhatsApp phone + employee number + PIN" to registration by Employee ID with phone number as a second unique key (see Registration).
The staff console is built in React (already the plan's accepted alternative) inside the same web app, with role-based pages.
What stays
8 phases, gate reviews, test IDs, CI, handoff notes, decision records and the definition of done.
All business rules (leave, OT, shift swap, salary advance, grievance timers, humans decide).
Data stack: PostgreSQL, Redis, Qdrant, LangGraph, OpenMetadata, Langfuse.
New architecture, top to bottom
1.
Web app (React + TypeScript, Vite): worker chat page, registration page, and staff pages (approvals, cases, analytics) shown by role.
2.
REST API (FastAPI, /api/v1): registration, session, chat, requests, cases, reports. OpenAPI docs generated from code.
3.
Agents and services: router, HR tools, policy search, LangGraph workflows, grievance service, analytics agent.
4.
Data stores: PostgreSQL, Redis, Qdrant, OpenMetadata catalog.
1 / 10
Registration
A new user registers with Employee ID and phone number; both must be unique, and the system rejects any duplicate with a clear message.
1.
The user types an Employee ID.
2.
The system looks it up and shows the employee's name, company and section so the user can confirm it is them. An unknown ID shows "Employee ID not found. Please check the number or contact HR."
3.
The user enters their phone number.
4.
Before creating the account, the system checks both values:
Employee ID already registered → "This Employee ID is already registered. Contact HR if this is not you."
Phone number already registered → "This phone number is already linked to another account."
Phone number does not match the one in HR records → "Phone number does not match our records. Contact HR."
5.
Both checks pass → the account is created and the action is written to the audit log.
The database enforces the rule too: employee_id and phone_number each have a unique constraint on the user table, so two requests at the same moment cannot both succeed.
Access (settled 2026-12-16: both safeguards are used). With no login step, anyone who knows a colleague's Employee ID could open the chat and read that person's payslip. That breaks the plan's rule "each worker sees only their own data." Two safeguards are used:
After registration, the user sets a 4-digit PIN (stored as an Argon2 hash) and enters it to start a session; 3 wrong PINs lock the account for 30 minutes, as in the original plan.
The lookup in step 2 is rate-limited and shows only name, company and section, so it cannot be used to list employees.
Phase 0: Foundations (3 days)
Goal: "hello" typed in the browser is echoed back by the API, the whole stack starts with make up, and CI is green for backend and frontend.
2 / 10
ID
Task
Est. days
Status vs old plan
T0.1
Repo layout, pyproject.toml, ruff, mypy, pre-commit, Makefile
0.5
Unchanged (done, PR #1)
T0.2
Docker Compose: API, PostgreSQL, Redis; /health per dependency
0.5
Unchanged (done, PR #3); web service added in T0.4
T0.3
REST API skeleton: /api/v1 router, OpenAPI docs, CORS for the web app, one error format, request IDs, masked logging
0.5
Replaces WhatsApp webhook
T0.4
React app scaffold (Vite + TypeScript), ESLint, Prettier, Vitest; served by Compose; shows API health
0.5
Replaces dedupe
T0.5
Echo chat: POST /api/v1/chat returns the message; a simple chat page that sends and shows replies
0.5
Replaces simulator
T0.6
CI: backend lint, type check, tests, report by test ID
0.25
Done (PR #2); frontend lint and tests added in T0.4
T0.7
README, docs folders, templates, CHANGELOG, task board
0.25
Meta setup removed, so 0.5 → 0.25
Tests
ID
Type
What it proves
P0-U1
Unit
Chat request validation rejects empty or over-long messages
P0-U2
Unit
Errors use one JSON format with a request ID
P0-I1
Integration
The web app container builds and loads in Compose
P0-I2
Integration
/health turns unhealthy when Postgres or Redis is stopped (unchanged, passing)
3 / 10
ID Type What it proves
P0-S1
Security
CORS allows only the web app's origin; request size is limited
P0-E1
Conversation
Browser test: typing "hello" shows the echo in under 3 seconds (Playwright)
Gate G0: "hello" from the browser is echoed; make up starts API, web, Postgres and Redis on a clean machine; CI green.
Decisions to record: remove the WhatsApp channel (scope change); React + Vite for the web app; API versioning under /api/v1.
Phase 1: Identity and secure conversation (7 days)
Goal: a worker registers with Employee ID and phone number, chats in the web app in Sinhala, Tamil, English or Singlish, is remembered, and every action is audited.
ID
Task
Est.
Change
T1.1
LLMClient wrapper + FakeLLM
1
Unchanged
T1.2
employees, companies and users tables (unique employee_id, unique phone_number); seed 50 fake employees
0.5
phone_bindings becomes users; company table added
T1.3
Registration: GET /api/v1/employees/{id}/lookup (name, company and section only) and POST /api/v1/register with the duplicate checks; registration page in React
1
Replaces WhatsApp enrolment
T1.4
Session security: PIN set after registration (Argon2), session token, 15-minute verified session in Redis, lockout after 3 wrong PINs, HR unlock
1
PIN kept (agreed 2026-12-16)
T1.5
Language handling for text
0.75
Back (decided 2026-12-17)
4 / 10
ID Task Est. Change
T1.6
Conversation memory in Redis; reset and help commands
0.5
Unchanged
T1.7
Rate limit per user and per IP (lookup endpoint stricter)
0.25
Was per phone
T1.8
Append-only audit log; log masking for phone numbers and dates of birth
0.75
Unchanged
T1.9
System prompt v1 with version number
0.5
Unchanged
T1.10
Eval set v1: 20 messages, 5 per language; XHR replies in the right language, stays on topic and never invents pay data
0.75
Changed
Tests: P1-U1, P1-U2, P1-U4, P1-I4, P1-P1 and P1-E1 stay as written. P1-U3 uses 40 labelled messages instead of 60.
Changed and new:
ID
Type
What it proves
P1-I1
Integration
Registration succeeds with a valid Employee ID and phone number, and shows the right name, company and section
P1-I2
Integration
An unknown Employee ID gets "not found" and no data
P1-I3
Integration
Request 21 inside a minute is throttled with a polite message
P1-I5
Integration
A second registration with the same Employee ID is refused with its error message
P1-I6
Integration
A second registration with the same phone number is refused with its error message
P1-I7
Integration
Two registrations sent at the same moment create exactly one account
P1-A1
Access
The lookup endpoint returns only name, company and section, and is rate-limited
P1-V1
LLM eval
Of 20 messages, 5 per language: the right reply language in at least 17, and on topic with no invented pay data in at least 17
Decisions to record: registration rules and error messages; how to handle one phone shared by two workers (now blocked by the unique phone rule).
5 / 10
Phases 2 to 6
These phases keep their goals, lengths, tests and gates; only the tasks below change. Every other task runs as written in Phases.pdf.
Phase
Task
Change for the web version
2. HR self-service (10 d)
T2.6 Access control
Employee ID comes from the session token, never from the request body or the model
2
T2.8 Payslip reply
Shown as a payslip card or table in the chat, with a PDF download, instead of a WhatsApp image
3. Policy knowledge (8 d)
All
No change; citations shown as links in the chat
4. Request workflows (10 d)
T4.4 Medical certificate
Photo uploaded from the browser (file input or phone camera)
4
T4.5 Shift swap
The other worker consents through an in-app notification
4
T4.7 Approval service
Approve and reject in the React staff pages, not WhatsApp buttons; 24-hour escalation unchanged
4
T4.8 Human handoff
HR officer joins the chat from the staff pages
4
New T4.11 (from T4.10 slack)
In-app notification centre: request decided, swap asked, approval waiting
5. Grievance (7 d)
T5.1 Case model and anonymity
Boundary drops user ID, session token and IP address at intake (no phone number arrives any more)
5
T5.4 Follow-up relay
Case number and secret word entered in the web app
5
Tests P5-P1, P5-P2
Scan for user ID, session token and IP instead of phone number and WhatsApp message ID
6 / 10
Phase Task Change for the web version
6. Analytics (10 d)
T6.10 Supervisor summary
Shown as a dashboard page and on request in chat, not a morning WhatsApp message
6
Test P6-A2
A worker's session cannot reach analytics at all
T4.11 needs 0.5 days. To keep Phase 4 at 10 days, T4.10 (eval set) drops from 0.75 to 0.5 and T4.8 from 0.75 to 0.5, since handoff in a web app needs no separate silent mode.
Phase 7 and final handover
Phase 7 drops the two voice tasks (2.5 days) and spends that time on what a web app needs instead: working well on phones, end-to-end browser tests and web security. It stays at 10 days.
ID
Task
Est.
Change
T7.1
Voice in
—
Removed
T7.2
Voice out
—
Removed
T7.3
Onboarding: NIC and passbook photos uploaded in the browser, HR verifies every field
1.5
Upload instead of WhatsApp photo
T7.4
Notifications: in-app, plus optional email, with opt-out
0.75
Replaces WhatsApp templates
T7.5 to T7.11
MCP adapter, guardrails, observability, evals in CI, load tests, privacy pack, deployment
5.25
Unchanged
T7.12
Mobile-friendly and accessible UI: works on a phone browser, large text option, keyboard and screen-reader basics
1
New
T7.13
End-to-end browser tests (Playwright) for the main journeys, run in CI
1
New
7 / 10
ID Task Est. Change
T7.14
Web security: content security policy, safe output rendering (no XSS), secure session token storage
0.5
New
Tests: P7-V1 and P7-V2 (voice) are removed. P7-UAT3 runs by text in a phone browser. New:
ID
Type
What it proves
P7-E2
Conversation
Register, payslip question, leave request, anonymous grievance and a manager question all pass in the browser in CI
P7-S2
Security
20 script-injection attempts in chat and forms are shown as text, never run
P7-U1
Usability
Main pages score at least 90 for accessibility in a Lighthouse check
Gate G7: the web app works on a phone browser, the end-to-end suite is green, the pilot checklist is complete, and evals run in CI.
Final handover (5 days): unchanged, except the final demo is in the browser and shows a worker, a supervisor, a committee member and a manager by text.
Tech stack changes
Four layers change; every other layer in Plan.pdf stays as written.
Layer
Old default
New default
Licence
User channel
Meta WhatsApp Cloud API
React + TypeScript web app, built with Vite
MIT
Local testing channel
Own chat simulator
The web app itself, plus API tests and Playwright browser tests
Apache-2.0 (Playwright)
Staff console
FastAPI + HTMX (React accepted)
React pages in the same web app, shown by role
MIT
8 / 10
Layer Old default New default Licence
Speech
Whisper + Sinhala/Tamil TTS
Removed
—
Frontend quality (new)
—
ESLint, Prettier, Vitest
MIT
The frontend lives in a new web/ folder at the repo root, with its own package.json, and runs as a fourth service in Docker Compose. Exact versions are pinned when T0.4 adds them.
Existing work and next steps
Three of the four finished tasks carry over unchanged, so no work is lost.
PR
Task
What happens
#1
T0.1 Repo skeleton
Keep and merge
#2
T0.6 CI
Keep and merge; T0.4 adds frontend jobs
#3
T0.2 Compose + /health
Keep and merge; T0.4 adds the web service
#4
Old T0.3 WhatsApp webhook
Close without merging; reuse masking.py and the logging test in the new T0.3
Next steps
Senior reviews this change plan and answers the open questions
Write decision record 0001: remove WhatsApp, move to web app + REST API
Update the task board (Phase 0, 1, 4, 7 rows) to match this plan
Merge PRs #1, #2, #3 in order; close PR #4
Start new T0.3 (REST API skeleton) from main
Open questions
All six questions were answered on 2026-12-16; see "Agreements with the senior" at the top.
