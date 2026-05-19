import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ingest_normal_batch_high_confidence():
    payload = {
        "readings": [
            {
                "device_id": "sensor_001",
                "timestamp": "2026-05-19T10:00:00",
                "temperature": 21.5,
                "pressure": 101.2,
            },
            {
                "device_id": "sensor_001",
                "timestamp": "2026-05-19T10:01:00",
                "temperature": 22.0,
                "pressure": 101.3,
            },
        ]
    }
    response = client.post("/ingest", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["confidence_score"] >= 0.7
    assert body["review_required"] is False
    assert body["routed_to_review_queue"] is False
    assert len(body["readings"]) == 2


def test_ingest_missing_temperature_routes_to_review():
    payload = {
        "readings": [
            {
                "device_id": "sensor_002",
                "timestamp": "2026-05-19T10:00:00",
                "temperature": None,
            }
        ]
    }
    response = client.post("/ingest", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["confidence_score"] < 0.7
    assert body["review_required"] is True
    assert body["routed_to_review_queue"] is True
    healed = body["readings"][0]["healed_values"]["temperature"]
    assert isinstance(healed, float)


def test_ingest_anomaly_gets_imputed():
    payload = {
        "readings": [
            {
                "device_id": "sensor_001",
                "timestamp": "2026-05-19T10:02:00",
                "temperature": 500.0,
                "pressure": 101.1,
            }
        ]
    }
    response = client.post("/ingest", json=payload)
    body = response.json()
    temp_result = next(r for r in body["readings"][0]["field_results"] if r["field"] == "temperature")
    assert temp_result["anomaly_detected"] is True
    assert temp_result["imputed"] is True
    assert body["readings"][0]["healed_values"]["temperature"] != 500.0


def test_single_ingest_endpoint():
    response = client.post(
        "/ingest/single",
        json={
            "device_id": "sensor_003",
            "timestamp": "2026-05-19T10:00:00",
            "temperature": 21.0,
        },
    )
    assert response.status_code == 200
    assert len(response.json()["readings"]) == 1
