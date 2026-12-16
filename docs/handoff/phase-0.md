# Phase 0 handoff: Foundations

Author: Kaumini98 | Planned: day 1 to 3 | Actual: 8 to 15 Dec 2026 (T0.1 to T0.7 built, in review) | Tag: `phase-0-gate` (not created yet)

## 1. Summary
A user can open the XHR web page, type a message and see the API send it back. The whole
system starts with `make up`, and every Phase 0 test passes in CI. **Reviewer, please know
first: gate G0 is not met yet**, because no Phase 0 pull request is merged into `main`; the
senior will review and merge them, and the gate date is still pending.

## 2. Scope delivered
Compared with [web-change-plan.md](../reference/web-change-plan.md). "Built, in review"
means the work is finished and its pull request is open. By the plan's definition of done, a
task is Done only after it is merged to `main`.

| Task | Status | Note |
| --- | --- | --- |
| T0.1 Repo layout and tools | Built, in review (PR #1) | It came before CI; its code is tested by CI in the later PRs |
| T0.2 Docker Compose and `/health` | Built, in review (PR #3) | Redis replaced by Valkey in PR #9 |
| T0.3 REST API skeleton | Built, in review (PR #5) | Replaces the WhatsApp webhook (PR #4, closed) |
| T0.4 React app scaffold | Built, in review (PR #6) | |
| T0.5 Echo chat | Built, in review (PR #7) | |
| T0.6 CI | Built, in review (PR #2) | Web checks added in PR #6 |
| T0.7 Documents and task board | Built, in review (PR #8) | Documents written; task board up to date |

**Gate G0**

| Must be true | State on 15 Dec |
| --- | --- |
| "hello" from the browser is echoed | Yes, P0-E1 passes |
| `make up` starts all four services on a clean machine | Yes on a fresh Linux machine in CI. Not tried on a clean Windows + WSL2 machine |
| CI green | Green on every open PR that has CI (#2, #3, #5, #6, #7). **Not on `main`**, which has no code yet |

## 3. Architecture now

```mermaid
flowchart TD
    B["Browser on your computer"] -->|"loads the page, port 5173"| W["web: React app (Vite)"]
    B -->|"/api/v1/chat and /health, port 8000"| A["api: FastAPI"]
    A -->|"health check only"| P[("PostgreSQL 16")]
    A -->|"health check only"| R[("Valkey 8.1 (service name: redis)")]
```

- **New services:** `web`, `api`, `postgres` and `redis` (runs Valkey), all in `docker-compose.yml`.
- **Endpoints:** `GET /health`, `GET /api/v1/version`, `POST /api/v1/chat`, and `/docs`.
- **Every request** gets a request ID, then the CORS check, then the 64 KB size limit. Logs
  hide any number of 9 digits or more, and message text is never logged.
- **Tables, graphs, HR tools, background jobs:** none yet.
- **Changed from the plan:** WhatsApp, the simulator and voice are removed (decision 0001).
  Valkey replaces Redis because of its licence (decision 0003).

## 4. Run, test, demo
- **Prerequisites and setup:** see the [README](../../README.md). Until the PRs are merged,
  run `git checkout phase-0/T0.7-docs` after cloning.
- **Environment variables:** `APP_ENV`, `LOG_LEVEL`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
  `POSTGRES_DB`, `API_HOST_PORT`, `POSTGRES_HOST_PORT`, `REDIS_HOST_PORT`, `WEB_HOST_PORT`,
  `DATABASE_URL`, `REDIS_URL`, `HEALTH_TIMEOUT_SECONDS`, `WEB_ORIGIN`, `VITE_API_URL`,
  `MAX_REQUEST_BYTES`
- **Start from clean:** `cp .env.example .env && make install && make up`
- **All tests:** `make e2e-install` (once), then `make test`. There are no evals in this phase.

**Demo script**

| Step | Do this | Expect |
| --- | --- | --- |
| 1 | Open <http://localhost:5173> | "API health: ok" |
| 2 | Type `hello` and press Enter | "You: hello", then "XHR: hello" |
| 3 | Open <http://localhost:8000/docs> | The list of API endpoints |
| 4 | Run `docker compose stop redis`, then open <http://localhost:8000/health> | `"redis": "down"` |
| 5 | Run `docker compose start redis`, wait a few seconds, reload | `"status": "ok"` |

## 5. Test and eval results
Coverage: 96.9% of `app/`. 55 tests passed, 0 failed, 0 skipped
([CI run on PR #7](https://github.com/Kaumini98/xhr/actions/runs/49516944122)).
Full report: [reports/phase-0-test-report.md](../../reports/phase-0-test-report.md)

| Test ID | Type | Result | Note |
| --- | --- | --- | --- |
| P0-U1 | Unit | Pass | Empty and over-long messages refused |
| P0-U2 | Unit | Pass | One error format with a request ID |
| P0-I1 | Integration | Pass | Web app loads in Compose |
| P0-I2 | Integration | Pass | `/health` notices a stopped PostgreSQL or Valkey |
| P0-S1 | Security | Pass | CORS and request size limit |
| P0-E1 | Conversation | Pass | 0.43 s for the whole test; limit 3 s |

Failure during the phase: the first CI runs failed because an action version did not exist.
It was fixed the same day by pinning `v10.4.2`.

## 6. Decisions
All three are **Accepted**, based on the senior's written reply of 15 Dec.

| Record | Decision | Main reason |
| --- | --- | --- |
| [0001](../decisions/0001-remove-whatsapp-move-to-web-app.md) | Remove WhatsApp; React web app + REST API | Scope change, confirmed in writing by the senior |
| [0002](../decisions/0002-react-vite-typescript-and-api-v1.md) | React + Vite + TypeScript; API under `/api/v1` | One app for worker and staff pages; the API can change safely later |
| [0003](../decisions/0003-indirect-and-tool-licences.md) | Allow the extra licences listed there; switch `redis:7` to Valkey | Our tools bring in licences outside the original list |

## 7. Known issues and technical debt
| No. | Issue | Severity | Suggested fix | Owner |
| --- | --- | --- | --- | --- |
| 1 | No Phase 0 PR is merged; `main` has no code or CI | High | Review and merge in order: #1, #2, #3, #5, #6, #7, #8 (T0.7), then the Valkey PR | Reviewer |
| 2 | Gate review date and answers to the six open questions are still pending | High | Senior will give both; Phase 1 waits for them | Senior |
| 3 | `redis:7` was Redis 7.4.12, whose licence is not MIT, Apache-2.0 or BSD | Medium | Switch to Valkey (accepted alternative in Plan.pdf). **Fixed on 16 Dec:** now `valkey/valkey:8.1.13` (BSD-3-Clause); see 0003 | Kaumini |
| 4 | `main` is not protected (free plan): Plan.pdf requires it, but GitHub Free does not offer it for private repos | Medium | Paid GitHub plan or company repo; until then, never push to `main` directly | Senior |
| 5 | Phase 0 is late: planned 3 days, ran 8 to 15 Dec | Medium | Tell the senior now, as Plan.pdf asks when a phase is more than 2 days late. Agree to move a named task to the backlog or use days from the final week | Kaumini and senior |
| 6 | The `web` container runs Vite's development server | Medium | Serve the built files before any real deployment (T7.11) | Kaumini |
| 7 | Setup not tried on a clean Windows + WSL2 machine | Medium | Ask someone to follow the README before the gate | Kaumini |
| 8 | Task board was not up to date | Low | **Fixed on 16 Dec:** `XHR_Task_Board.xlsx` is up to date | Kaumini |
| 9 | Old WhatsApp leftovers: empty `app/channel/` folder, branches `T0.3-webhook` and `T0.4-dedupe` | Low | Delete after the gate | Kaumini |

## 8. Estimates against actuals
| Task | Estimate (days) | Actual (days) | Why different |
| --- | --- | --- | --- |
| T0.1 | 0.5 | 0.5 | - |
| T0.2 | 0.5 | 0.5 | - |
| T0.3 | 0.5 | 0.5 | 0.25 on the dropped webhook and 0.25 on the REST API |
| T0.4 | 0.5 | 0.5 | - |
| T0.5 | 0.5 | 0.25 | T0.3 and T0.4 had already built the error format, the API call helper, CI and the web container, so T0.5 only added one endpoint and one page |
| T0.6 | 0.25 | 0.5 | Includes 0.25 on 10 Dec for editor setup and planning |
| T0.7 | 0.25 | 0.25 | - |
| Valkey switch | - | 0.1 | Not planned: added after decision 0003 was accepted |

Total: estimated 3.0, actual 3.0 for T0.1 to T0.7, or 3.1 with the Valkey switch. Tool setup on 8 Dec (1.0 in the session note) is
not in the estimate or this total. By the calendar, the phase was planned for 3 working days
but ran from 8 to 15 Dec, with work on 8, 9, 10, 11, 12 and 15 Dec.
The Valkey switch followed on 16 Dec.

What I would estimate differently next time: estimate tasks that build on earlier foundations
lower, and estimate first-time setup (tools, Docker, CI) higher, because setup made Phase 0
run late.

## 9. Security and privacy check
- [x] No secrets in the repository (git history searched for passwords, keys and tokens on
  15 Dec; only placeholder and test values found)
- [ ] Log scan clean: not fully done. Masking is tested, and the API log had no long numbers
  after the checks on 15 Dec. The full scan is P1-P1 in Phase 1
- [x] Access and privacy tests: zero failures (5 security tests; no access or privacy tests
  exist yet, because there is no personal data)
- [x] Synthetic data only

## 10. For the next phase
**What Phase 1 uses from this phase**
- The `/api/v1` router, error format and request IDs, for registration and login (T1.3, T1.4)
- PostgreSQL and Valkey, which are running but empty. T1.2 adds the first tables
- Log masking. Add dates of birth and PINs: today only numbers of 9 digits or more are hidden
- The chat page, where `POST /api/v1/chat` will call the assistant instead of echoing

**Risks I see**
- Without a PIN or another check, anyone who knows an Employee ID could read that person's data
- The open questions below can change T1.2 to T1.5, so starting early risks redoing work

**Questions for the senior.** All six are still open. The senior will answer them (confirmed
15 Dec), and Phase 1 needs the answers before it starts:
1. **Access after registration:** is a PIN (or another check) used each session, so that one
   worker cannot read another's payslip by typing their Employee ID?
2. **Languages:** do Sinhala, Tamil and Singlish text replies stay, now that voice is removed?
3. **Company details:** which fields does the lookup show (company name, plant, department,
   line)? Is there more than one company?
4. **Phone check:** does registration compare the phone number with HR records, or only check
   that it is not already used?
5. **Staff users:** do supervisors, HR officers, committee members and managers register the
   same way, or does an admin create their accounts?
6. **Timeline:** does the project stay at 70 working days?
