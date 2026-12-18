"""T1.5: replies in the worker's language, and the "language" command."""

import logging
import string

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.core import replies
from app.core.config import Settings
from app.core.language import LANGUAGES, Language
from app.core.llm import FakeLLM, LLMError
from tests.conftest import add_account, log_in, run_sql, use_fake_llm

SINGLISH = "mage padiya kiyada"


def say(client: TestClient, message: str) -> str:
    response = client.post("/api/v1/chat", json={"message": message})
    assert response.status_code == 200
    return str(response.json()["reply"])


def asked_for(fake: FakeLLM) -> list[str]:
    """The language named at the end of each prompt that was sent."""
    return [prompt.text.rsplit("Reply in ", 1)[1].rstrip(".") for prompt in fake.prompts]


def saved(db: Settings) -> list[str | None]:
    rows = run_sql(db, "SELECT preferred_language FROM users ORDER BY employee_id")
    return [language for (language,) in rows]


def test_T1_5_model_is_told_the_language_of_each_message(logged_in: TestClient) -> None:
    fake = use_fake_llm(logged_in, ["ok"] * 5)

    for message in ("මගේ පඩිය කීයද?", "என் சம்பளம் எவ்வளவு?", "How much is my pay?", SINGLISH, "123"):
        say(logged_in, message)

    # "123" is unclear, so XHR stays with the language before it.
    assert asked_for(fake) == ["සිංහල", "தமிழ்", "English", "Singlish", "Singlish"]


@pytest.mark.parametrize(
    ("typed", "language"),
    [
        ("language sinhala", "sinhala"),
        (" LANGUAGE  Tamil ", "tamil"),
        ("language english", "english"),
        ("language singlish", "singlish"),
        ("language සිංහල", "sinhala"),
        ("language தமிழ்", "tamil"),
    ],
)
def test_T1_5_command_saves_the_choice_and_it_wins(
    logged_in: TestClient, db: Settings, typed: str, language: Language
) -> None:
    fake = use_fake_llm(logged_in, ["ok"] * 2)

    assert say(logged_in, typed) == replies.LANGUAGE_SET[language]
    assert saved(db) == [language]
    say(logged_in, "How much is my pay?")
    say(logged_in, SINGLISH)

    assert asked_for(fake) == [replies.NAMES[language]] * 2
    assert say(logged_in, "help") == replies.HELP[language]


def test_T1_5_choice_survives_reset_and_login_until_auto(
    logged_in: TestClient, db: Settings
) -> None:
    add_account(logged_in, 2)
    fake = use_fake_llm(logged_in, ["ok"] * 3)
    say(logged_in, "language sinhala")

    assert say(logged_in, "reset") == replies.RESET["sinhala"]
    log_in(logged_in, 2)  # another worker is not affected
    say(logged_in, SINGLISH)
    log_in(logged_in, 1)
    say(logged_in, SINGLISH)
    assert say(logged_in, "language auto") == replies.LANGUAGE_AUTO["sinhala"]
    assert saved(db) == [None, None]
    say(logged_in, SINGLISH)

    assert asked_for(fake) == ["Singlish", "සිංහල", "Singlish"]


def test_T1_5_menu_shows_the_choice_and_changes_nothing(
    logged_in: TestClient, db: Settings
) -> None:
    fake = use_fake_llm(logged_in, [])

    assert "Your language now: auto." in say(logged_in, "language")
    say(logged_in, "language tamil")
    menu = say(logged_in, "language french")

    assert "தமிழ்" in menu and '"language auto"' in menu
    assert saved(db) == ["tamil"]
    assert fake.calls == []


def test_T1_5_sentence_about_language_goes_to_the_model(
    logged_in: TestClient, db: Settings
) -> None:
    fake = use_fake_llm(logged_in, ["Ask HR."])

    assert say(logged_in, "language problem with my supervisor") == "Ask HR."
    assert len(fake.calls) == 1
    assert saved(db) == [None]


def test_T1_5_invisible_character_does_not_crash(logged_in: TestClient) -> None:
    use_fake_llm(logged_in, ["ok"])
    assert say(logged_in, "\x1c") == "ok"  # Python sees no word in it


def test_T1_5_failure_message_is_in_the_workers_language(logged_in: TestClient) -> None:
    use_fake_llm(logged_in, [LLMError("timeout")])

    failed = logged_in.post("/api/v1/chat", json={"message": SINGLISH})

    assert failed.status_code == 503
    assert failed.json()["error"]["message"] == replies.NO_ANSWER["singlish"]


def test_T1_5_language_and_message_are_never_logged(
    logged_in: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="app")
    use_fake_llm(logged_in, ["ok"])

    say(logged_in, "language singlish")
    say(logged_in, SINGLISH)

    assert "chat kind=language" in caplog.text
    for private in (*LANGUAGES, *replies.NAMES.values(), SINGLISH):
        assert private not in caplog.text


def test_T1_5_database_refuses_other_languages(worker: TestClient, db: Settings) -> None:
    with pytest.raises(IntegrityError, match="ck_users_preferred_language_known"):
        run_sql(db, "UPDATE users SET preferred_language = 'french'")


def test_T1_5_every_fixed_reply_has_four_languages() -> None:
    names = (
        "NAMES",
        "RESET",
        "HELP",
        "NO_ANSWER",
        "TOO_MANY_STEPS",
        "LANGUAGE_SET",
        "LANGUAGE_AUTO",
        "LANGUAGE_MENU",
    )
    for name in names:
        texts = getattr(replies, name)
        assert set(texts) == set(LANGUAGES), name
        fields = [{f for _, f, _, _ in string.Formatter().parse(t) if f} for t in texts.values()]
        assert all(found == fields[0] for found in fields), name
    for text in replies.HELP.values():
        assert all(f'"{command}"' in text for command in ("reset", "language", "help"))
