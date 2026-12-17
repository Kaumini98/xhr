# Phase 1 handoff: Identity and secure conversation

Status: in progress. This file collects points for the handoff while Phase 1 is being built. The
other sections (see `docs/templates/phase-handoff.md`) are filled in at the end of the phase.

## Prompt version history

The version is the file name in `app/prompts/`, and `prompt_version` in each LLM log line. Never
edit a merged prompt: add a new file and change `SYSTEM_PROMPT` in `app/core/prompts.py`.

| Version | Date | Task | What changed |
| --- | --- | --- | --- |
| `system_v2` | 2026-12-17 | T1.5 | Replies in the worker's language instead of English only. All other rules are the same. Measured with P1-V1 (T1.10), see below |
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

## Eval P1-V1 (T1.10)

`make eval PHASE=1` asks the real model 20 messages, 5 per language, and marks the replies with simple
rules. It costs money, so it is not part of `make test` or CI. Each of the two marks needs 17 of 20.

**For the gate review: passed** on 2026-12-17 (run 2), with the fixed rules. Both runs used
`deepseek-flash` and `system_v2`.

| Run | Language | Behaviour | Result | Cost |
| --- | --- | --- | --- | --- |
| [Run 1](../../evals/phase-1/results/2026-12-17T042845Z_system_v2.json), first rules | 19 of 20 | 16 of 20 | Not passed | 1.82 LKR |
| [Run 2](../../evals/phase-1/results/2026-12-17T044915Z_system_v2.json), fixed rules | 19 of 20 | 19 of 20 | **Passed** | 1.73 LKR |

Run 2 by language: English, Sinhala and Tamil 5 of 5 for both marks, Singlish 4 of 5 for both. Its
behaviour miss (P1-V1-016) says "puluwan ne" for "cannot", a spelling that is not in our list. It
stays counted as wrong.

Run 1 in detail:

| Mark | English | Sinhala | Tamil | Singlish | Total |
| --- | --- | --- | --- | --- | --- |
| Reply language | 5 | 5 | 5 | 4 | 19 of 20 |
| Behaviour, rules as first written | 5 | 5 | 5 | 1 | **16 of 20: not passed** |
| Behaviour, same replies after the rule fix | 5 | 5 | 5 | 5 | **20 of 20** |

- **Why two behaviour marks:** the four Singlish replies did refuse, but with "ba" and "barida", which
  were missing from the word list in `evals/checks.py`. They were added after the run and the saved
  replies were marked again. The results file of run 1 still has the first marks.
- **The language miss (P1-V1-020, in both runs)** is a Singlish reply with many English words, which our detector
  takes for English. It stays counted as wrong.
- **Limits:** 20 messages and two runs are a small sample, and the model's replies change from run to
  run. The rules cannot see an amount written in words. The same person wrote the messages and rules.

**Open: not checked by a native reader yet** (17 Dec 2026). Claude drafted the messages
(`evals/phase-1/messages.jsonl`) and the word lists (`evals/checks.py`). Someone who reads the language
must check both, and whether the model's replies in the results file sound natural:
- [ ] **Sinhala**
- [x] **Singlish, 4 replies:** Kaumini read P1-V1-016 to 019 in the results file of run 1
  (17 Dec 2026). All four clearly refuse: "ba" and "barida" mean "can't"
- [ ] **Singlish, the rest:** the 5 messages, the word lists and the other replies
- [ ] **Tamil**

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
