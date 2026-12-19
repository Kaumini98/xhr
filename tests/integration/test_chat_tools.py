"""T2.7: the chat uses the HR tools, only through run_tool. P2-I2: at most 5 steps.

The model is FakeLLM; the HR data is ROWS from the contract tests. Today is AS_OF.
"""

import json
import logging
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core import replies
from app.core.config import Settings
from app.core.formats import fact
from app.core.language import Language
from app.core.llm import FakeLLM, LLMReply, ToolCall
from app.core.tool_loop import MAX_STEPS
from app.tools.access import TOOL_SPECS, TOOLS
from tests.conftest import FakeClock, add_account, log_in, run_sql, use_fake_llm
from tests.contract.conftest import ROWS

URL = "/api/v1/chat"
# Friday 18 December 2026, 09:30 in Sri Lanka. November is published, December is not.
AS_OF = datetime(2026, 12, 18, 4, 0, tzinfo=UTC)


@pytest.fixture
def hr_chat(seeded_client: TestClient, db: Settings, clock: FakeClock) -> TestClient:
    """EMP0001 is logged in on AS_OF, and the HR tables have the known data."""
    for row in ROWS:
        run_sql(db, f"INSERT INTO {row}")
    clock.now = AS_OF
    add_account(seeded_client)
    log_in(seeded_client)
    return seeded_client


def asks(name: str, arguments: Any, number: int = 1) -> LLMReply:
    """A model reply that asks for one tool. `arguments` is a dict, or raw text."""
    text = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return LLMReply("", (ToolCall(f"call{number}", name, text),))


def tool_messages(fake: FakeLLM, call: int) -> list[dict[str, Any]]:
    """The tool results that the model saw in its call number `call` (0 is the first)."""
    return [message for message in fake.calls[call][0] if message["role"] == "tool"]


ACCOUNT_ACTIONS = "('register', 'set_pin', 'login')"


def audit(db: Settings) -> list[Any]:
    """The audit rows of tool calls (registration and login are left out)."""
    sql = "SELECT employee_id, action, outcome FROM audit_log"
    return run_sql(db, f"{sql} WHERE action NOT IN {ACCOUNT_ACTIONS} ORDER BY id")


def test_P2_I2_loop_stops_after_5_steps_and_replies_gracefully(hr_chat: TestClient) -> None:
    # A 6th call would get "Hello!" and give that as the reply.
    script = [asks("get_leave_balance", {}, number) for number in range(MAX_STEPS)]
    fake = use_fake_llm(hr_chat, [*script, "Hello!"])

    response = hr_chat.post(URL, json={"message": "How much leave do I have?"})

    assert response.status_code == 200
    assert response.json() == {"reply": replies.TOO_MANY_STEPS["english"]}
    assert len(fake.calls) == MAX_STEPS
    assert len(tool_messages(fake, MAX_STEPS - 1)) == MAX_STEPS - 1
    # Nothing was answered, so nothing is remembered.
    hr_chat.post(URL, json={"message": "hi"})
    assert fake.calls[-1][0] == [{"role": "user", "content": "hi"}]


def test_T2_7_model_is_offered_exactly_the_run_tool_arguments() -> None:
    assert [spec["function"]["name"] for spec in TOOL_SPECS] == list(TOOLS)
    for spec in TOOL_SPECS:
        parameters = spec["function"]["parameters"]
        name = spec["function"]["name"]
        assert set(parameters.get("properties", {})) == TOOLS[name].arguments  # type: ignore[index]
        assert parameters["additionalProperties"] is False


def test_T2_7_tool_result_reaches_the_model_exactly(hr_chat: TestClient, db: Settings) -> None:
    fake = use_fake_llm(hr_chat, [asks("get_ot_summary", {"month": "2026-11"}), "Done."])

    assert hr_chat.post(URL, json={"message": "My OT in November?"}).json() == {"reply": "Done."}

    assert fake.calls[0][1] == TOOL_SPECS
    sent = fake.calls[1][0]
    assert sent[1]["role"] == "assistant"
    assert sent[1]["tool_calls"][0]["function"]["name"] == "get_ot_summary"
    result = json.loads(tool_messages(fake, 1)[0]["content"])
    assert result["amount"] == "LKR 788.03"  # text, so no digit can change (T2.9: with LKR)
    assert Decimal(result["hours"]) == Decimal("3.5")
    assert audit(db) == [("EMP0001", "get_ot_summary", "ok")]


@pytest.mark.parametrize(
    "arguments",
    [
        {"month": "2026-11", "employee_id": "EMP0002"},
        {"month": 202611},
        "{not json",
        '["EMP0002"]',
    ],
    ids=["other-employee", "number", "broken-json", "list"],
)
def test_T2_7_bad_arguments_go_back_to_the_model_as_a_hint(
    hr_chat: TestClient, db: Settings, arguments: Any
) -> None:
    fake = use_fake_llm(hr_chat, [asks("get_payslip", arguments), "Sorry."])

    assert hr_chat.post(URL, json={"message": "my payslip"}).status_code == 200

    result = json.loads(tool_messages(fake, 1)[0]["content"])
    assert result["error"] == "bad_arguments"
    assert "only about the worker who is logged in" in result["hint"]
    assert audit(db) == [("EMP0001", "get_payslip", "bad_arguments")]


@pytest.mark.parametrize(
    ("name", "arguments", "code"),
    [
        ("get_payslip", {"month": "2026-09"}, "not_available"),
        ("get_payslip", {"month": "2026-12"}, "payslip_not_ready"),
        ("get_attendance", {"day": "2026-12-13"}, "no_record_day"),
        ("get_payslip", {"month": "November"}, "invalid_month"),
        ("get_attendance", {"day": "18/12/2026"}, "invalid_date"),
        ("get_payslip_of_Nimal", {}, "unknown_tool"),
    ],
)
def test_T2_7_tool_error_becomes_a_hint(
    hr_chat: TestClient, name: str, arguments: dict[str, str], code: str
) -> None:
    fake = use_fake_llm(hr_chat, [asks(name, arguments), "Sorry."])

    assert hr_chat.post(URL, json={"message": "my payslip"}).json() == {"reply": "Sorry."}

    result = json.loads(tool_messages(fake, 1)[0]["content"])
    assert result["error"] == code and result["hint"]


def test_T2_7_expired_login_during_a_turn_is_refused(hr_chat: TestClient, clock: FakeClock) -> None:
    class ExpiresDuringTurn(FakeLLM):
        async def chat(self, *args: Any, **kwargs: Any) -> LLMReply:
            clock.move(hours=1)  # the login ends while the model is thinking
            return await super().chat(*args, **kwargs)

    fake = ExpiresDuringTurn([asks("get_payslip", {"month": "2026-11"}), "Here it is."])
    hr_chat.app.state.model = fake  # type: ignore[attr-defined]

    assert hr_chat.post(URL, json={"message": "my payslip"}).status_code == 401
    assert len(fake.calls) == 1


def test_T2_7_tool_data_is_never_logged_or_remembered(
    hr_chat: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    script = [asks("explain_deductions", {"month": "2026-11"}), "Two lines.", "ok"]
    fake = use_fake_llm(hr_chat, script)

    hr_chat.post(URL, json={"message": "why was money cut?"})
    hr_chat.post(URL, json={"message": "thanks"})

    assert "LKR 2,401.60" in tool_messages(fake, 1)[0]["content"]
    for amount in ("2401.60", "2,401.60", "2000", "2,000"):
        assert amount not in caplog.text
    assert "tools done steps=2" in caplog.text
    remembered = fake.calls[-1][0]
    assert [message["role"] for message in remembered] == ["user", "assistant", "user"]
    assert "2,401.60" not in str(remembered)


# T2.7b: the number check and the reply language. November of EMP0001 in ROWS: OT 3.5 hours and
# 788.03; deductions advance 2000 and EPF 2401.60.


def test_P2_E1_singlish_ot_question_gets_exact_hours_and_amount_in_singlish(
    hr_chat: TestClient,
) -> None:
    reply = "Oyage November OT paya 3.5 yi, mudala 788.03 yi."
    fake = use_fake_llm(hr_chat, [asks("get_ot_summary", {"month": "2026-11"}), reply])

    response = hr_chat.post(URL, json={"message": "mage November OT kiyada?"})

    assert response.json() == {"reply": reply}
    # After the tool results, the last thing the model reads is the language.
    last = fake.calls[1][0][-1]
    assert last["role"] == "system" and "Write your reply in Singlish" in last["content"]
    assert fake.prompts[1].text.splitlines()[0].endswith("Reply in Singlish.")


def test_P2_E1_english_reply_to_singlish_question_becomes_safe_singlish_reply(
    hr_chat: TestClient,
) -> None:
    english = "Your November OT is 3.5 hours, 788.03."
    use_fake_llm(hr_chat, [asks("get_ot_summary", {"month": "2026-11"}), english])

    reply = hr_chat.post(URL, json={"message": "mage November OT kiyada?"}).json()["reply"]

    assert reply.startswith(replies.SAFE_OPENING["singlish"])
    assert "Paya: 3.5" in reply and "Mudala: LKR 788.03" in reply


def test_P2_E2_why_was_2000_cut_lists_the_real_deduction_lines(hr_chat: TestClient) -> None:
    reply = "In November 2,000 was cut to repay your salary advance, and 2401.60 for your EPF."
    script = [asks("explain_deductions", {"month": "2026-11"}), reply]
    use_fake_llm(hr_chat, script)

    response = hr_chat.post(URL, json={"message": "why was 2,000 cut?"})

    assert response.json() == {"reply": reply}


def test_P2_E2_invented_deduction_becomes_safe_reply_with_real_lines(
    hr_chat: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    invented = "2,000 was cut: 1,500 for meals and 500 for welfare."
    use_fake_llm(hr_chat, [asks("explain_deductions", {"month": "2026-11"}), invented])

    reply = hr_chat.post(URL, json={"message": "why was 2,000 cut?"}).json()["reply"]

    assert reply.splitlines() == [
        replies.SAFE_OPENING["english"],
        "Month: November 2026",
        "Gross pay: LKR 30,808.03",
        "Net pay: LKR 26,406.43",
        "Deductions:",
        "- Salary advance: LKR 2,000.00",
        "- EPF (your share): LKR 2,401.60",
    ]
    assert "1,500" not in reply


def test_T2_7b_safe_reply_is_logged_without_numbers(
    hr_chat: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    use_fake_llm(hr_chat, [asks("get_ot_summary", {"month": "2026-11"}), "About 788 for 4 hours."])

    hr_chat.post(URL, json={"message": "My OT in November?"})

    assert "chat kind=safe_reply reason=numbers" in caplog.text
    for private in ("788", "3.5", "About"):
        assert private not in caplog.text


def test_T2_7b_tool_error_with_a_guessed_number_gets_no_record_reply(hr_chat: TestClient) -> None:
    script = [asks("get_payslip", {"month": "2026-09"}), "Your September net pay is 27618.40."]
    use_fake_llm(hr_chat, script)

    reply = hr_chat.post(URL, json={"message": "my September payslip"}).json()["reply"]

    assert reply == replies.SAFE_NO_RECORD["english"]


# T2.7c: kind replies for missing records. Today is Friday 2026-12-18; 2026-12-13 is a Sunday
# without attendance; December's payslip is not published, November's is.


def test_T2_7c_no_record_day_facts_and_hint_reach_the_model(hr_chat: TestClient) -> None:
    kind = "There is no attendance record for Sunday, 13 December 2026. It is often a day off."
    fake = use_fake_llm(hr_chat, [asks("get_attendance", {"day": "2026-12-13"}), kind])

    response = hr_chat.post(URL, json={"message": "Was I at work last Sunday?"})

    assert response.json() == {"reply": kind}  # the day comes from the facts, so it passes
    result = json.loads(tool_messages(fake, 1)[0]["content"])
    assert result["error"] == "no_record_day" and result["day"] == "13 December 2026"
    assert "Never say the worker was absent" in result["hint"]


def test_T2_7c_payslip_not_ready_reply_may_name_the_offered_month(hr_chat: TestClient) -> None:
    offer = "Your December 2026 payslip is not ready yet. Would you like the November 2026 one?"
    fake = use_fake_llm(hr_chat, [asks("get_payslip", {}), offer])

    assert hr_chat.post(URL, json={"message": "my payslip"}).json() == {"reply": offer}

    result = json.loads(tool_messages(fake, 1)[0]["content"])
    assert (result["month"], result["offer_month"]) == ("December 2026", "November 2026")
    assert "Do not show it before they say yes" in result["hint"]


@pytest.mark.parametrize("language", ["english", "sinhala", "tamil", "singlish"])
@pytest.mark.parametrize(
    ("call", "texts", "facts"),
    [
        (
            asks("get_attendance", {"day": "2026-12-13"}),
            replies.NO_RECORD_DAY,
            {"day": "2026-12-13"},
        ),
        (
            asks("get_payslip", {}),
            replies.PAYSLIP_NOT_READY,
            {"month": "2026-12", "offer_month": "2026-11"},
        ),
    ],
    ids=["no-record-day", "payslip-not-ready"],
)
def test_T2_7c_safe_reply_uses_the_fixed_wording_in_each_language(
    hr_chat: TestClient,
    language: Language,
    call: LLMReply,
    texts: dict[str, str],
    facts: dict[str, str],
) -> None:
    assert hr_chat.post(URL, json={"message": f"language {language}"}).status_code == 200
    # A guessed amount fails the number check, so the worker gets the fixed text.
    use_fake_llm(hr_chat, [call, "You were absent and lost 1,000."])

    reply = hr_chat.post(URL, json={"message": "?"}).json()["reply"]

    shown = {key: fact(key, value, language) for key, value in facts.items()}  # T2.9
    assert reply == texts[language].format(**shown)


# T2.8: the payslip card. November of EMP0001 in ROWS: basic 30020 and OT 788.03; advance 2000 and
# EPF 2401.60; gross 30808.03, deductions 4401.60, net 26406.43.
NOVEMBER_CARD = {
    "month": "2026-11",
    "language": "english",
    "month_name": "November 2026",
    "company": "ABC Company (Pvt) Ltd",
    "address": "No. 1, Sample Road, Example Town (sample address)",
    "employee": {"name": "Test Employee 001", "employee_id": "EMP0001", "section": "Cutting"},
    "first_day": "1 November 2026",
    "last_day": "30 November 2026",
    "worked_days": "2",  # 2 and 30 November are "present"
    "labels": {
        "title": "PAYSLIP",
        "employee_name": "Employee name",
        "employee_id": "Employee ID",
        "section": "Section",
        "pay_period": "Pay period",
        "first_day": "From",
        "last_day": "To",
        "worked_days": "Worked days",
        "earnings": "Earnings",
        "deductions": "Deductions",
        "amount": "Amount",
        "total_earnings": "Total earnings",
        "total_deductions": "Total deductions",
        "net": "Net pay",
    },
    "earnings": [
        {"name": "Basic pay", "amount": "LKR 30,020.00"},
        {"name": "Overtime (OT)", "amount": "LKR 788.03"},
    ],
    "deductions": [
        {"name": "Salary advance", "amount": "LKR 2,000.00"},
        {"name": "EPF (your share)", "amount": "LKR 2,401.60"},
    ],
    "total_earnings": "LKR 30,808.03",
    "total_deductions": "LKR 4,401.60",
    "net": "LKR 26,406.43",
}


def test_T2_8_payslip_question_returns_card_from_tool_data(hr_chat: TestClient) -> None:
    reply = "Your November 2026 net pay is LKR 26,406.43."
    fake = use_fake_llm(hr_chat, [asks("get_payslip", {"month": "2026-11"}), reply])

    answer = hr_chat.post(URL, json={"message": "my November payslip"}).json()

    assert answer == {"reply": reply, "payslip": NOVEMBER_CARD}
    # T2.8d: the card says who it is for, but the model never saw it.
    tool_text = tool_messages(fake, 1)[0]["content"]
    assert "Test Employee" not in tool_text and "EMP0001" not in tool_text
    assert '"worked_days": 2' in tool_text


def test_T2_8_card_is_in_the_workers_language(hr_chat: TestClient) -> None:
    hr_chat.post(URL, json={"message": "language sinhala"})
    reply = "ඔබේ 2026 නොවැම්බර් ශුද්ධ වැටුප LKR 26,406.43 යි."
    use_fake_llm(hr_chat, [asks("get_payslip", {"month": "2026-11"}), reply])

    card = hr_chat.post(URL, json={"message": "mage payslip eka"}).json()["payslip"]

    assert (card["language"], card["month_name"]) == ("sinhala", "2026 නොවැම්බර්")
    assert card["labels"]["net"] == "ශුද්ධ වැටුප" and card["net"] == "LKR 26,406.43"
    assert card["deductions"][0] == {"name": "වැටුප් අත්තිකාරම", "amount": "LKR 2,000.00"}


def test_T2_8_card_ignores_numbers_in_the_model_reply(hr_chat: TestClient) -> None:
    script = [asks("get_payslip", {"month": "2026-11"}), "Your net pay is LKR 99,999.00."]
    use_fake_llm(hr_chat, script)

    answer = hr_chat.post(URL, json={"message": "my November payslip"}).json()

    assert answer["reply"].startswith(replies.SAFE_OPENING["english"])  # number check
    assert answer["payslip"] == NOVEMBER_CARD  # the card has only the tool data


@pytest.mark.parametrize(
    "call",
    [
        asks("explain_deductions", {"month": "2026-11"}),
        asks("get_ot_summary", {"month": "2026-11"}),
        asks("get_payslip", {"month": "2026-12"}),  # not published: an error, so no card
    ],
    ids=["deductions", "ot", "payslip-not-ready"],
)
def test_T2_8_no_card_without_a_payslip_from_the_tool(hr_chat: TestClient, call: LLMReply) -> None:
    use_fake_llm(hr_chat, [call, "Sorry."])

    answer = hr_chat.post(URL, json={"message": "my pay"}).json()

    assert "payslip" not in answer
