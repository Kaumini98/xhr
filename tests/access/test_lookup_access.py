"""P1-A1: the lookup shows only name, company and section, and is rate-limited."""

import httpx
from fastapi.testclient import TestClient

from app.core.rate_limit import TOO_MANY_TRIES


def test_P1_A1_lookup_returns_only_name_company_section(seeded_client: TestClient) -> None:
    before = seeded_client.get("/api/v1/employees/EMP0001/lookup").json()
    body = {"employee_id": "EMP0001", "phone": "0000000001"}
    assert seeded_client.post("/api/v1/register", json=body).status_code == 201
    after = seeded_client.get("/api/v1/employees/EMP0001/lookup").json()

    assert set(before) == {"name", "company", "section"}
    assert after == before  # also does not reveal that the person has registered


def test_P1_A1_there_is_no_way_to_list_employees(seeded_client: TestClient) -> None:
    for path in ("/api/v1/employees", "/api/v1/employees/", "/api/v1/employees/%25/lookup"):
        assert seeded_client.get(path).status_code == 404


def test_P1_A1_lookup_is_rate_limited(seeded_client: TestClient) -> None:
    def lookup(number: int) -> httpx.Response:
        return seeded_client.get(f"/api/v1/employees/EMP{number:04d}/lookup")

    assert [lookup(number).status_code for number in range(1, 11)] == [200] * 10

    refused = lookup(11)

    assert refused.status_code == 429
    assert set(refused.json()) == {"error"}  # no employee data
    assert refused.json()["error"]["message"] == TOO_MANY_TRIES
