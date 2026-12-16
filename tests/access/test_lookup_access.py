"""P1-A1: the lookup shows only name, company and section. (T1.7 adds the rate-limit half.)"""

from fastapi.testclient import TestClient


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
