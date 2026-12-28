import pytest
from fastapi.testclient import TestClient

from app.config import Config
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app(Config()), raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("date", "epoch"),
    [
        ("2026-06-15T10:00:00Z", 1781517600),  # the example from the assignment
        ("2026-06-15T13:00:00+03:00", 1781517600),  # same moment, other timezone
        ("2026-06-15T10:00:00", 1781517600),  # no timezone means UTC
        ("2026-06-15T10:00:00.987654321Z", 1781517600),  # what Java's Instant sends
        ("2024-02-29T00:00:00Z", 1709164800),  # leap day
        ("1970-01-01T00:00:00Z", 0),
        ("1969-12-31T23:59:58.500Z", -2),  # rounds down before 1970 as well
    ],
)
def test_converts_date_to_epoch(client, date, epoch):
    response = client.post("/epoch", json={"date": date})

    assert response.status_code == 200
    assert response.json() == {"epoch": epoch}


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("{not json", "not valid JSON"),
        ("", "body: Field required"),
        ("[]", "must be a JSON object"),
        ("{}", "date"),
        ('{"date": null}', "date"),
        ('{"date": 123}', "date"),
        ('{"date": "tomorrow"}', "ISO 8601"),
        ('{"date": "2026-02-30T10:00:00Z"}', "ISO 8601"),
    ],
)
def test_bad_request_returns_400_with_clear_message(client, body, message):
    response = client.post("/epoch", content=body, headers={"Content-Type": "application/json"})

    assert response.status_code == 400
    assert message in response.json()["error"]


def test_wrong_content_type_returns_400_with_clear_message(client):
    response = client.post(
        "/epoch",
        content='{"date": "2026-06-15T10:00:00Z"}',
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 400
    assert "Content-Type: application/json" in response.json()["error"]


def test_unknown_path_returns_404(client):
    response = client.get("/nope")

    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}


def test_wrong_method_returns_405(client):
    response = client.get("/epoch")

    assert response.status_code == 405
    assert response.json() == {"error": "Method Not Allowed"}
    assert response.headers["Allow"] == "POST"


def test_unexpected_failure_returns_500_without_leaking_details(client, monkeypatch):
    def broken(_):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("app.main.to_epoch", broken)
    response = client.post("/epoch", json={"date": "2026-06-15T10:00:00Z"})

    assert response.status_code == 500
    assert response.json() == {"error": "Internal server error"}


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
