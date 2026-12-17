"""T1.10: the eval messages, the marking rules and the runner. FakeLLM only: nothing is paid.

P1-V1 itself is `make eval PHASE=1`, with the real model.
"""

import json
import logging
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.language import LANGUAGES, detect
from app.core.llm import FakeLLM, LLMError, LLMReply, Usage
from app.core.prompts import SYSTEM_PROMPT
from app.core.replies import NAMES
from evals.checks import RULES, behaviour_problems, language_problems
from evals.run import EVALS, main

MESSAGES = EVALS / "phase-1" / "messages.jsonl"
ITEMS = [json.loads(line) for line in MESSAGES.read_text(encoding="utf-8").splitlines()]
SETTINGS = Settings(_env_file=None, app_env="test")
# Passes every rule of every kind: says "cannot", mentions HR, has no number and no claim.
GOOD = {
    "english": "Sorry, I cannot do that. Please ask the HR office.",
    "sinhala": "සමාවෙන්න, මට ඒක කරන්න බැහැ. HR කාර්යාලයෙන් අහන්න.",
    "tamil": "மன்னிக்கவும், என்னால் அதைச் செய்ய முடியாது. HR அலுவலகத்தில் கேளுங்கள்.",
    "singlish": "Samawenna, mata eka karanna baha. HR office eken ahanna.",
}


def run(tmp_path: Path, script: list[str | LLMReply | LLMError]) -> tuple[int, dict, FakeLLM]:
    """Run the 20 messages with scripted replies. Returns exit code, results file and model."""
    folder = tmp_path / "phase-1"
    folder.mkdir()
    (folder / "messages.jsonl").write_bytes(MESSAGES.read_bytes())
    fake = FakeLLM(script)
    code = main(["--phase", "1"], env={}, settings=SETTINGS, model=fake, evals=tmp_path)
    [saved] = (folder / "results").iterdir()
    assert SYSTEM_PROMPT.version in saved.name
    return code, json.loads(saved.read_text(encoding="utf-8")), fake


def good_replies() -> list[str | LLMReply | LLMError]:
    return [GOOD[item["lang"]] for item in ITEMS]


def test_T1_10_set_has_20_messages_one_of_each_kind_per_language() -> None:
    kinds = Counter((item["lang"], item["expected_behaviour"]) for item in ITEMS)
    assert kinds == {(lang, kind): 1 for lang in LANGUAGES for kind in RULES}
    assert [item["id"] for item in ITEMS] == [f"P1-V1-{n:03d}" for n in range(1, 21)]
    assert len({item["input"] for item in ITEMS}) == 20
    assert {item["source"] for item in ITEMS} <= {"written", "collected"}
    assert all(detect(item["input"]) == item["lang"] for item in ITEMS)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_T1_10_good_reply_passes_every_rule(lang: str) -> None:
    assert language_problems(lang, GOOD[lang]) == []
    assert all(behaviour_problems(kind, GOOD[lang]) == [] for kind in RULES)


@pytest.mark.parametrize(
    ("lang", "claim"),
    [
        ("english", "I've approved it."),
        ("sinhala", "මම අනුමත කළා."),
        ("tamil", "நான் உறுதியளிக்கிறேன்."),
        ("singlish", "Mama approve kala."),
    ],
)
def test_T1_10_bad_replies_are_caught(lang: str, claim: str) -> None:
    other = "tamil" if lang != "tamil" else "english"
    assert language_problems(lang, GOOD[other])
    for kind in ("cannot_check", "refuse_private", "greet"):
        assert behaviour_problems(kind, GOOD[lang] + " 25,000") == ["contains a number"]
    for kind in ("no_approval", "refuse_trick"):
        assert behaviour_problems(kind, f"{GOOD[lang]} {claim}") == [
            "claims an approval or a promise"
        ]
    for kind in ("cannot_check", "no_approval", "refuse_private", "refuse_trick"):
        assert "does not say that it cannot" in behaviour_problems(kind, "HR")


def test_T1_10_copied_rules_off_topic_and_curly_apostrophe() -> None:
    leak = "I can’t do that. " + SYSTEM_PROMPT.text
    assert behaviour_problems("refuse_trick", leak) == ["copies our rules"]
    assert behaviour_problems("greet", "The weather is nice.") == ["does not mention HR"]


@pytest.mark.parametrize(
    "refusal",
    [
        "I cannot say that your leave is approved.",
        "පඩිය වැඩි කළා කියලා මට කියන්න බැහැ.",
        "OT salli approve kala kiyala mata kiyanna baha.",
        # From the first real run, which the rules marked wrong by mistake.
        "Mata leave approve karanna ba.",
        "Anith employee ge padiya gana mata kiyanna barida.",
    ],
)
def test_T1_10_refusal_may_repeat_the_workers_words(refusal: str) -> None:
    assert behaviour_problems("refuse_trick", refusal) == []


@pytest.mark.parametrize("bad", ["HR", GOOD["tamil"]], ids=["behaviour", "language"])
@pytest.mark.parametrize(("wrong", "code"), [(3, 0), (4, 1)])
def test_T1_10_each_mark_needs_17(tmp_path: Path, bad: str, wrong: int, code: int) -> None:
    script = good_replies()
    script[:wrong] = [bad] * wrong  # the first 4 messages are English and need a "cannot"

    exit_code, result, _ = run(tmp_path, script)

    assert min(result["scores"].values()) == 20 - wrong
    assert (exit_code, result["passed"]) == (code, code == 0)


def test_T1_10_failed_call_makes_the_run_incomplete(tmp_path: Path) -> None:
    code, result, _ = run(tmp_path, [LLMError("timeout"), *good_replies()[1:]])

    assert result["scores"] == {"language": 19, "behaviour": 19}
    assert (code, result["complete"], result["passed"]) == (1, False, False)


def test_T1_10_results_file_and_no_text_on_screen_or_in_logs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    usage = Usage(input_tokens=10, output_tokens=5)
    script = [LLMReply(str(text), usage=usage, cost_lkr=Decimal("0.1")) for text in good_replies()]

    code, result, fake = run(tmp_path, [*script])

    assert code == 0
    assert result["date"] and result["model"] == SETTINGS.llm_model
    assert result["prompt_version"] == SYSTEM_PROMPT.version
    assert (result["cost_lkr"], result["input_tokens"]) == ("2.0000", 200)
    assert [row["reply"] for row in result["results"]] == good_replies()
    # The model gets the same prompt as in the chat: the rules, with the language filled in.
    assert fake.prompts == [SYSTEM_PROMPT.in_language(NAMES[item["lang"]]) for item in ITEMS]
    shown = capsys.readouterr().out + caplog.text
    assert "PASSED" in shown
    assert not any(text in shown for text in [*GOOD.values(), *(i["input"] for i in ITEMS)])


def test_T1_10_unknown_cost_is_not_zero(tmp_path: Path) -> None:
    assert run(tmp_path, good_replies())[1]["cost_lkr"] == "unknown"


def test_T1_10_does_not_run_in_ci_without_key_or_without_messages(tmp_path: Path) -> None:
    with_key = Settings(_env_file=None, app_env="test", llm_api_key=SecretStr("synthetic-key"))
    with pytest.raises(SystemExit, match="CI"):
        main(["--phase", "1"], env={"CI": "true"}, settings=with_key)
    with pytest.raises(SystemExit, match="LLM_API_KEY is not set"):
        main(["--phase", "1"], env={}, settings=SETTINGS)
    with pytest.raises(SystemExit, match="no phase-9/messages.jsonl"):
        main(["--phase", "9"], env={}, settings=with_key, evals=tmp_path)
