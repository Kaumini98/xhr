# 0001: Remove WhatsApp; move to a React web app and a FastAPI REST API

Date: 2026-12-15 | Status: Proposed | Phase: 0 | Task: T0.3 to T0.5, T0.7

The senior asked for this change verbally. **Written confirmation is pending**; Plan.pdf
requires scope changes to be agreed in writing. Change the status to Accepted when it arrives.

## Context
The original plan used WhatsApp as the only way to talk to XHR, with voice in Phase 7. The
senior changed the direction to a browser-based assistant, without voice. The full effect
on every phase is in [web-change-plan.md](../reference/web-change-plan.md).

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| A. Keep WhatsApp (original plan) | Workers use an app they already know; phone number helps identify them | Needs Meta setup, signature checks, a simulator and message templates | Webhook was built in PR #4 (+722 lines, CI green). Never tested with a real phone: the Meta setup was not finished |
| B. React web app + REST API | No Meta account; worker chat and staff pages share one app; can be tested in a real browser in CI | We must build registration and login safety ourselves; workers must open a web page | Built in PRs #5 to #7. P0-E1: "hello" echoed in a real browser, 0.43 s test time in CI (limit 3 s) |
| C. Both channels | Widest reach | Two channels to build, secure and test in the same 70 days | Not built or measured. Both channel parts above would be needed |

## Decision
Option B: remove WhatsApp and voice, and build a React web app on a FastAPI REST API.

## Consequences
- Easier: local testing and demos need only a browser. The change plan estimates that about
  80% of the original plan carries over.
- Harder: there is no phone channel to help identify the worker. Without a PIN or another
  check, someone who knows a colleague's Employee ID could read their payslip.
- Watch: web security (script injection, session tokens) and use on phone browsers, both
  planned for Phase 7.
- PR #4 was closed without merging. `masking.py` and the logging test were reused.

## Revisit when
The senior's written answer differs from this record, or workers cannot use a browser at work.
