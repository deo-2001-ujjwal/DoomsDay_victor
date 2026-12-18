import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_login_and_me(client):
    r = client.post("/api/auth/login", json={"email": "admin@titan-ai.local", "password": "titan123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "Administrator"


def test_dashboard_and_machines(client):
    ov = client.get("/api/dashboard/overview")
    assert ov.status_code == 200
    data = ov.json()
    assert data["kpis"]["total_machines"] == 24

    ms = client.get("/api/machines")
    assert ms.status_code == 200
    assert len(ms.json()) == 24

    detail = client.get("/api/machines/M-102")
    assert detail.status_code == 200
    assert detail.json()["machine"]["machine_code"] == "M-102"


def test_ml_prediction_and_physical_bounds(client):
    r = client.post(
        "/api/ml/predict",
        json={
            "machine_type": "H",
            "air_temperature": 303.0,
            "process_temperature": 311.5,
            "rotational_speed": 1320,
            "torque": 64.0,
            "tool_wear": 225,
            "threshold": 0.5,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert 0.0 <= body["failure_probability"] <= 1.0
    assert len(body["contributing_factors"]) > 0

    # Impossible negative RPM should be rejected
    bad = client.post(
        "/api/ml/predict",
        json={
            "machine_type": "H",
            "air_temperature": 300.0,
            "process_temperature": 310.0,
            "rotational_speed": -500,
            "torque": 40.0,
            "tool_wear": 50,
        },
    )
    assert bad.status_code == 400


def test_what_if_and_xai(client):
    wi = client.post(
        "/api/ml/what-if",
        json={
            "machine_type": "M",
            "air_temperature": 300.0,
            "process_temperature": 310.0,
            "rotational_speed": 1500,
            "torque": 40.0,
            "tool_wear": 50,
        },
    )
    assert wi.status_code == 200
    assert "simulated_health_index" in wi.json()

    xai = client.get("/api/ml/xai/M-102")
    assert xai.status_code == 200
    assert len(xai.json()["local_contributions"]) > 0


def test_dependency_financial_replay_and_copilot(client):
    dep = client.post("/api/ops/dependencies/simulate-failure/2?downtime_hours=8")
    assert dep.status_code == 200
    assert "capacity_reduction_pct" in dep.json()

    fin = client.get("/api/ops/financial/overview")
    assert fin.status_code == 200
    assert fin.json()["currency"] == "INR"

    rep = client.get("/api/ml/replay/unit/1")
    assert rep.status_code == 200
    assert rep.json()["unit_label"] == "cycles"

    cop = client.post("/api/knowledge/copilot", json={"query": "Which machines are currently at risk?"})
    assert cop.status_code == 200
    assert "Machines" in cop.json()["sources"]


def test_reports_download(client):
    pdf = client.get("/api/knowledge/reports/download?report_type=factory_health&format=pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert len(pdf.content) > 500

    xlsx = client.get("/api/knowledge/reports/download?report_type=factory_health&format=xlsx")
    assert xlsx.status_code == 200
    assert len(xlsx.content) > 500
