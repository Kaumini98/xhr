# Eval item format

One JSON object per line in `evals/phase-N/<set>.jsonl`. `source` is `collected` (from a
real person) or `written` (by you).

```json
{"id": "P2-V1-017", "lang": "singlish", "input": "mata me mase OT peya kiyada", "expected_tool": "get_ot_summary", "expected_fields": ["hours", "amount"], "source": "collected"}
```
