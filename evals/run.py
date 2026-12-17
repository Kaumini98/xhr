"""Asks the REAL model the eval messages and marks its replies (T1.10, P1-V1). It costs money.

    make eval PHASE=1

Reads evals/phase-N/messages.jsonl and saves one file in evals/phase-N/results/. That file has the
replies, which is allowed because every message is made up. The screen and the logs never do.
Never part of `make test` or CI.
"""

import argparse
import asyncio
import json
import os
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings
from app.core.language import LANGUAGES, reply_language
from app.core.llm import ChatModel, LLMClient, LLMError
from app.core.prompts import SYSTEM_PROMPT
from app.core.replies import NAMES
from evals.checks import behaviour_problems, language_problems

EVALS = Path(__file__).parent
PASS_MARK = 17  # of 20, for each of the two marks (web-change-plan.md)
MARKS = ("language", "behaviour")


async def ask(model: ChatModel, item: dict[str, Any]) -> dict[str, Any]:
    """Send one message as the chat does (app/core/chat.py), and mark the reply."""
    language = reply_language(None, item["input"], [])
    prompt = SYSTEM_PROMPT.in_language(NAMES[language])
    row: dict[str, Any] = {**item, "reply": None, "error": None, "cost_lkr": None}
    try:
        reply = await model.chat([{"role": "user", "content": item["input"]}], prompt=prompt)
    except LLMError as error:
        problems = [f"no reply: {error.reason}"]
        return {**row, "error": error.reason, "problems": dict.fromkeys(MARKS, problems)}
    return {
        **row,
        "reply": reply.content,
        "input_tokens": reply.usage.input_tokens,
        "output_tokens": reply.usage.output_tokens,
        "cost_lkr": reply.cost_lkr,
        "problems": {
            "language": language_problems(item["lang"], reply.content),
            "behaviour": behaviour_problems(item["expected_behaviour"], reply.content),
        },
    }


async def run_eval(
    items: list[dict[str, Any]], model: ChatModel, settings: Settings, now: datetime
) -> dict[str, Any]:
    """Ask every message, one at a time, and return what goes in the results file."""
    rows = [await ask(model, item) for item in items]

    def score(mark: str, lang: str | None = None) -> int:
        return sum(1 for r in rows if lang in (None, r["lang"]) and not r["problems"][mark])

    scores = {mark: score(mark) for mark in MARKS}
    answered = [row for row in rows if row["error"] is None]
    costs = [row["cost_lkr"] for row in answered]
    complete = len(answered) == len(rows)
    for row in rows:  # JSON has no Decimal
        row["cost_lkr"] = None if row["cost_lkr"] is None else f"{row['cost_lkr']:.4f}"
    return {
        "date": now.isoformat(timespec="seconds"),
        "provider": settings.llm_provider,
        "model": settings.llm_model,
        "prompt_version": SYSTEM_PROMPT.version,
        "items": len(rows),
        "pass_mark": PASS_MARK,
        "scores": scores,
        "scores_by_language": {n: {mark: score(mark, n) for mark in MARKS} for n in LANGUAGES},
        "complete": complete,
        "passed": complete and min(scores.values()) >= PASS_MARK,
        "input_tokens": sum(row["input_tokens"] for row in answered),
        "output_tokens": sum(row["output_tokens"] for row in answered),
        "cost_lkr": "unknown" if None in costs else f"{sum(costs, Decimal(0)):.4f}",
        "results": rows,
    }


def summary(result: dict[str, Any]) -> str:
    """The marks for the screen: IDs and reasons, never a message or a reply."""
    lines = [f"{result['model']}, {result['prompt_version']}, cost {result['cost_lkr']} LKR"]
    for mark in MARKS:
        parts = ", ".join(f"{n} {s[mark]}" for n, s in result["scores_by_language"].items())
        total = f"{result['scores'][mark]}/{result['items']}"
        lines.append(f"{mark:<10}{total} (needs {result['pass_mark']}): {parts}")
    for row in result["results"]:
        for mark in MARKS:
            lines += [f"  {row['id']} {mark}: {problem}" for problem in row["problems"][mark]]
    if not result["complete"]:
        lines.append("INCOMPLETE: some calls to the model failed, so this run cannot pass")
    lines.append("PASSED" if result["passed"] else "NOT PASSED")
    return "\n".join(lines)


def save(result: dict[str, Any], folder: Path) -> Path:
    """Write one new file. Mode "x" refuses to overwrite an older result."""
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromisoformat(result["date"]).strftime("%Y-%m-%dT%H%M%SZ")
    path = folder / f"{stamp}_{result['prompt_version']}.json"
    with path.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return path


def main(
    argv: list[str] | None = None,
    *,
    env: Mapping[str, str] = os.environ,
    settings: Settings | None = None,
    model: ChatModel | None = None,
    evals: Path = EVALS,
) -> int:
    """Returns 0 if the eval passed, else 1. Tests pass their own settings, model and folder."""
    parser = argparse.ArgumentParser(description="Run the evals with the real model")
    parser.add_argument("--phase", type=int, required=True)
    folder = evals / f"phase-{parser.parse_args(argv).phase}"
    if env.get("CI"):
        sys.exit("Evals cost money, so they do not run in CI")
    if not (folder / "messages.jsonl").exists():
        sys.exit(f"There is no {folder.name}/messages.jsonl")
    settings = settings or get_settings()
    if model is None:
        try:
            # Not build_model(): without a key that returns the echo, and we would grade that.
            model = LLMClient(settings)
        except ValueError as error:
            sys.exit(f"Cannot run the evals: {error}")

    lines = (folder / "messages.jsonl").read_text(encoding="utf-8").splitlines()
    items = [json.loads(line) for line in lines]
    result = asyncio.run(run_eval(items, model, settings, datetime.now(UTC)))
    path = save(result, folder / "results")
    print(summary(result))
    print(f"Saved in {path}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
