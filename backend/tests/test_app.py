import os
import sys
import tempfile

os.environ["SKIP_GLOBAL_APP"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import create_app  # noqa: E402


def make_client():
    database = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    database.close()
    app = create_app(
        {
            "TESTING": True,
            "DB_ENGINE": "sqlite",
            "SQLITE_PATH": database.name,
            "SEED_DATA": "false",
        }
    )
    return app.test_client()


def mission_payload():
    return {
        "name": "Scarlet Comet",
        "spacecraft": "NSV Comet",
        "destination": "Mars",
        "commander": "Commander Test",
        "objective": "Verify the complete mission workflow.",
        "priority": "High",
        "launch_date": "2027-01-15",
    }


def test_health_endpoint():
    client = make_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["database"] == "connected"


def test_create_update_and_delete_mission():
    client = make_client()

    created = client.post("/api/missions", json=mission_payload())
    assert created.status_code == 201
    mission = created.get_json()["mission"]
    assert mission["name"] == "Scarlet Comet"
    assert mission["signal_strength"] > 0

    updated = client.patch(
        f"/api/missions/{mission['id']}",
        json={"progress": 100, "status": "Completed"},
    )
    assert updated.status_code == 200
    assert updated.get_json()["mission"]["status"] == "Completed"

    stats = client.get("/api/stats").get_json()
    assert stats["total_missions"] == 1
    assert stats["completed_missions"] == 1

    deleted = client.delete(f"/api/missions/{mission['id']}")
    assert deleted.status_code == 200
    assert client.get("/api/missions").get_json()["missions"] == []


def test_validation_and_duplicate_name():
    client = make_client()
    invalid = client.post("/api/missions", json={"name": "Incomplete"})
    assert invalid.status_code == 400

    assert client.post("/api/missions", json=mission_payload()).status_code == 201
    duplicate = client.post("/api/missions", json=mission_payload())
    assert duplicate.status_code == 409


def test_prometheus_metrics():
    client = make_client()
    client.post("/api/missions", json=mission_payload())
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"nebula_app_up 1" in response.data
    assert b'nebula_missions_total{status="Planning"} 1' in response.data
