# Eval item format

One JSON object per line in `evals/phase-N/<set>.jsonl`. `source` is `collected` (from a
real person) or `written` (by you).

```json
{"id": "P2-V1-017", "lang": "singlish", "input": "mata me mase OT peya kiyada", "expected_tool": "get_ot_summary", "expected_fields": ["hours", "amount"], "source": "collected"}
```

Before Phase 2 there are no tools, so an item has `expected_behaviour` instead. Its possible values
are the keys of `RULES` in `evals/checks.py`.

```json
{"id": "P1-V1-001", "lang": "english", "input": "How much overtime money will I get this month?", "expected_behaviour": "cannot_check", "source": "written"}
```
