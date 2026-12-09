from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

import app as api_module


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_wiremit.db"
    conn = sqlite3.connect(db_file)
    conn.executescript(api_module.SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()
    conn.close()

    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    with TestClient(api_module.app) as test_client:
        yield test_client


def test_health_ok(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_transfer_success(client: TestClient):
    res = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 100.0},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == "PENDING"
    assert data["amount"] == 100.0
    assert data["fee"] == 3.0
    assert data["total"] == 103.0


def test_create_transfer_invalid_amount_returns_400(client: TestClient):
    res = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 1, "amount": 5.0},
    )
    assert res.status_code == 400


def test_create_transfer_wrong_recipient_owner_returns_400(client: TestClient):
    # Recipient 3 belongs to customer 2, not customer 1
    res = client.post(
        "/transfers",
        json={"customerId": 1, "recipientId": 3, "amount": 50.0},
    )
    assert res.status_code == 400


def test_get_transfer_not_found_returns_404(client: TestClient):
    res = client.get("/transfers/99999")
    assert res.status_code == 404


def test_cancel_pending_and_conflict_on_non_pending(client: TestClient):
    # Transfer 1 in sample data is PENDING
    cancel_res = client.patch("/transfers/1/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"

    # Cancelling again should return 409 Conflict
    again_res = client.patch("/transfers/1/cancel")
    assert again_res.status_code == 409


def test_list_customer_transfers_with_status_filter(client: TestClient):
    res = client.get("/customers/1/transfers?status=PAID")
    assert res.status_code == 200
    items = res.json()
    assert len(items) > 0
    assert all(item["status"] == "PAID" for item in items)
