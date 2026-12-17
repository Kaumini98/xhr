"""P1-P1: no PIN, full phone number or date of birth in the logs or the audit log (T1.8)."""

import asyncio
import logging
import re

import pytest
from fastapi.testclient import TestClient

from app.admin import run as admin
from app.core.config import Settings
from tests.conftest import PIN, RUN_AUDIT, RUN_LOGS, audit_text

BIRTHDAY = "1990-05-17"  # made up
# Independent of app/core/masking.py, so a mistake there is found here.
PRIVATE = {
    "phone number": r"\d{9}|\d{3} \d{3} \d{4}",
    "date of birth": r"(?<!\d)(19|20)\d\d[-/.]\d\d?[-/.]\d\d?|\d[-/.]\d\d?[-/.](19|20)\d\d(?!\d)",
    # As a whole word. "2580.1ms" is a time, not a PIN.
    "PIN": rf"(?<![\w.])({PIN}|7531|3690)(?!\w|\.\d)",
    "name": r"Test Employee",
}


def private_data_in(lines: list[str]) -> list[tuple[str, str]]:
    return [(kind, x) for x in lines for kind, rule in PRIVATE.items() if re.search(rule, x)]


def test_P1_P1_scan_finds_private_data() -> None:
    """Checks the scan itself: it must notice each kind."""
    bad = ["call +94771234567", "077 123 4567", BIRTHDAY, "17/05/1990", f"pin={PIN}", f'"{PIN}"']
    assert [x for _, x in private_data_in(bad)] == bad
    assert private_data_in(["POST /api/v1/login 200 2580.1ms", "EMP0001"]) == []


def test_P1_P1_full_journey_has_no_personal_data(
    seeded_client: TestClient, db: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    for logger in ("httpx", "httpx2"):  # the test's own client, not our app
        caplog.set_level(logging.CRITICAL, logger=logger)
    caplog.set_level(logging.DEBUG)

    def post(endpoint: str, **body: str) -> None:
        seeded_client.post(f"/api/v1/{endpoint}", json=body)

    account = {"employee_id": "EMP0001", "phone": "0000000001"}
    for typed in ("EMP0001", "0000000001", BIRTHDAY, PIN, "Test Employee 001"):
        seeded_client.get(f"/api/v1/employees/{typed}/lookup")
        post("register", employee_id=typed, phone="000 000 0001")
        post("login", employee_id=typed, pin="7531")
    post("register", **account)
    post("pin", **account, pin=PIN)
    post("login", employee_id="EMP0001", pin=PIN)
    post("chat", message=f"I was born on {BIRTHDAY}, call 0771234567, my PIN is {PIN}")
    post("logout")
    for _ in range(3):
        post("login", employee_id="EMP0001", pin="7531")
    asyncio.run(admin(db, "unlock", "EMP0001"))
    asyncio.run(admin(db, "reset-pin", "EMP0001"))
    logs = caplog.text.splitlines()  # before reading the audit log, which writes log lines too

    assert any("POST /api/v1/chat 200" in line for line in logs)
    assert private_data_in(logs) == []
    rows = audit_text(db)
    assert any("lockout" in row for row in rows)
    assert private_data_in(rows) == []


def test_P1_P1_whole_test_run_has_no_personal_data() -> None:
    """Runs after all other tests (see tests/conftest.py) and scans what they left behind."""
    assert RUN_LOGS and RUN_AUDIT, "nothing was collected: run this together with other tests"
    assert private_data_in(RUN_LOGS) == []
    assert private_data_in(RUN_AUDIT) == []
