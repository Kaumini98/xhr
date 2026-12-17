# Phase 1 handoff: Identity and secure conversation

Status: in progress. This file collects points for the handoff while Phase 1 is being built. The
other sections (see `docs/templates/phase-handoff.md`) are filled in at the end of the phase.

## Prompt version history

The version is the file name in `app/prompts/`, and `prompt_version` in each LLM log line. Never
edit a merged prompt: add a new file and change `SYSTEM_PROMPT` in `app/core/prompts.py`.

| Version | Date | Task | What changed |
| --- | --- | --- | --- |
| `system_v2` | 2026-12-17 | T1.5 | Replies in the worker's language instead of English only. All other rules are the same. Not yet measured with the eval set (T1.10) |
| `system_v1` | 2026-12-16 | T1.9 | First version. Never measured with an eval set |

## Language handling (T1.5, [decision 0009](../decisions/0009-languages.md))

Tried in the browser on 2026-12-17 with the real model: a pay question in English, Singlish, Sinhala
and Tamil was answered in the same language, with no amount. The `language` command and the saved
choice work too.

**Open: nobody has checked the texts yet** (17 Dec 2026). Claude drafted the fixed replies
(`app/core/replies.py`) and the test messages (`evals/phase-1/language.jsonl`). Someone who reads the
language must check both files:
- [ ] **Sinhala**
- [ ] **Singlish**
- [ ] **Tamil**

Until then, the P1-U3 result (40 of 40) is based on unchecked messages.

## To decide before any pilot with real data

**Audit log** (T1.8, [decision 0008](../decisions/0008-audit-log.md))
- [ ] **Add a separate database role.** The trigger stops mistakes in our code, but not a person
  who has the database password. The app should log in as a user that can only add audit rows.
- [ ] **Record which admin did it.** Today the audit log only says `admin`. This needs the staff
  accounts, which come later.
- [ ] **Decide how long to keep audit rows.** They are never deleted. "Delete my data" in Phase 7
  (P7-P1) also needs a way to make them anonymous, because they cannot be edited.

Decisions [0004](../decisions/0004-deepseek-for-development.md),
[0006](../decisions/0006-pin-and-sessions.md) and
[0007](../decisions/0007-memory-and-rate-limits.md) list more points to review before a pilot.
