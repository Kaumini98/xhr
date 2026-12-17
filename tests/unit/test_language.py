"""P1-U3: the language detector. T1.5: unclear and mixed messages, and which language wins."""

import json
from collections import Counter
from pathlib import Path

import pytest

from app.core.language import LANGUAGES, detect, reply_language

LABELLED = Path(__file__).parents[2] / "evals" / "phase-1" / "language.jsonl"


def test_P1_U3_detector_is_right_on_90_percent() -> None:
    items = [json.loads(line) for line in LABELLED.read_text(encoding="utf-8").splitlines()]
    assert Counter(item["lang"] for item in items) == dict.fromkeys(LANGUAGES, 10)
    assert len({item["input"] for item in items}) == 40

    wrong = [item for item in items if detect(item["input"]) != item["lang"]]

    details = [(item["id"], item["lang"], detect(item["input"])) for item in wrong]
    assert len(wrong) <= 4, details
    # A weak language must not hide behind the easy ones.
    assert all(n <= 2 for n in Counter(item["lang"] for item in wrong).values()), details


@pytest.mark.parametrize("text", ["ok", "123", "EMP0001", "?", "👍", "Thank you", "Nimal", ""])
def test_T1_5_unclear_message_has_no_language(text: str) -> None:
    assert detect(text) is None


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("salary slip එක download කරන්න", "sinhala"),
        ("என் leave balance", "tamil"),
        ("What does the word නිවාඩු mean here?", "english"),
        ("How do I apply for nivadu this month?", "english"),
        ("Give me one more day, the API wage page is down", "english"),
        ("MAGE SALARY EKA", "singlish"),
    ],
)
def test_T1_5_mixed_messages(text: str, language: str) -> None:
    assert detect(text) == language


def test_T1_5_choice_then_message_then_history_then_english() -> None:
    history = [
        {"role": "user", "content": "மேலும் உதவி வேண்டும்"},
        {"role": "assistant", "content": "ඔබට කොහොමද උදව් කරන්නේ?"},  # a reply does not count
        {"role": "user", "content": "ok"},
    ]
    assert reply_language("sinhala", "How much is my pay?", history) == "sinhala"
    assert reply_language(None, "mage padiya kiyada", history) == "singlish"
    assert reply_language(None, "123", history) == "tamil"
    assert reply_language(None, "123", []) == "english"
