import os
import tempfile

os.environ["REPAIR_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from fastapi.testclient import TestClient

from api import app

client = TestClient(app)
JOB = {"customer_name": "Asha Rao", "device": "Dell Inspiron", "fault": "No display", "estimated_cost": 2500}


def test_crud():
    r = client.post("/jobs", json=JOB)
    assert r.status_code == 201
    url = f"/jobs/{r.json()['id']}"
    assert client.put(url, json={**JOB, "status": "Repairing"}).json()["status"] == "Repairing"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("bad", [{"customer_name": "  "}, {"customer_name": "123"}, {"device": ""},
                                 {"fault": ""}, {"estimated_cost": 0}, {"estimated_cost": None},
                                 {"status": "Lost"}])
def test_invalid_input(bad):
    assert client.post("/jobs", json={**JOB, **bad}).status_code == 422


def test_delivery_needs_payment():
    assert client.post("/jobs", json={**JOB, "status": "Delivered"}).status_code == 422
    assert client.post("/jobs", json={**JOB, "status": "Delivered", "paid": True}).status_code == 201


def test_search_filter_summary():
    client.post("/jobs", json={**JOB, "device": "HP Pavilion"})
    assert len(client.get("/jobs", params={"search": "pavilion"}).json()) == 1
    assert all(j["status"] == "Delivered" for j in client.get("/jobs", params={"status": "Delivered"}).json())
    s = client.get("/summary").json()
    assert s["total"] == s["Received"] + s["Repairing"] + s["Delivered"]
