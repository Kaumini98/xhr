# Phase N handoff: <phase name>

Author: <name> | Planned: day X to Y | Actual: <dates> | Tag: `phase-N-gate`

## 1. Summary
Three sentences: what a user can do now that they could not before,
and the one thing the reviewer should know first.

## 2. Scope delivered
| Task | Status (Done / Partly / Deferred) | Note |
| --- | --- | --- |
| TN.1 | Done | |
| TN.2 | Partly | PDF payslip deferred to backlog, agreed with mentor 12 Jan |

## 3. Architecture now
- Updated diagram (link or image)
- New in this phase: services, tables, graphs, tools, background jobs
- Changed since last phase, and why

## 4. Run, test, demo
- Prerequisites and new environment variables (names only, no values)
- Start from clean: `make up && make seed`
- All tests: `make test` | Evals: `make eval PHASE=N`
- Demo script: the messages to send, in order, with the expected replies

## 5. Test and eval results
Coverage: <x>% on core, tools, graphs. Full report: `reports/phase-N-test-report.md`

| Test ID | Type | Result | Note |
| --- | --- | --- | --- |
| PN-U1 | Unit | Pass | |

| Eval | Items | Threshold | Score | Model | Prompt version |
| --- | --- | --- | --- | --- | --- |
| PN-V1 | 80 | 90% | 92.5% | <model> | v7 |

Failures during the phase and what was done about each.

## 6. Decisions
| Record | Decision | Main reason |
| --- | --- | --- |
| 0007 | Employee ID comes from the session, never from the model | Removes a whole class of leaks |

## 7. Known issues and technical debt
| No. | Issue | Severity | Suggested fix | Owner |
| --- | --- | --- | --- | --- |

## 8. Estimates against actuals
| Task | Estimate (days) | Actual (days) | Why different |
| --- | --- | --- | --- |

Total: estimated <x>, actual <y>. What I would estimate differently next time.

## 9. Security and privacy check
- [ ] No secrets in the repository (scan run on <date>)
- [ ] Log scan clean: no PIN, full phone number, NIC, bank account or pay amount
- [ ] Access and privacy tests: zero failures
- [ ] Synthetic data only

## 10. For the next phase
- What the next phase depends on from this one
- Risks I see
- Questions for the mentor

---

Submit it the day before each gate as `docs/handoff/phase-N.md`, and tag the commit
`phase-N-gate`. Two to three pages. The reviewer reads it before the demo.
