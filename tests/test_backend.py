import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_backend_routes_work():
    from fastapi.testclient import TestClient
    from backend.app import DEFAULT_SPEC, app
    from compiler.compile import load_spec

    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}

    empty_preview = client.get("/api/preview")
    assert empty_preview.status_code == 200
    assert empty_preview.json()["widgets"] == []

    posted = client.post("/api/preview", json={"spec": load_spec(DEFAULT_SPEC)})
    assert posted.status_code == 200
    assert posted.json()["widgets"]

    comp = client.get("/api/complete?q=Sharpe&limit=5")
    assert comp.status_code == 200
    assert "items" in comp.json()
