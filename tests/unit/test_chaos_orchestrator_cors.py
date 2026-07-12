import sys, os

_ORCHESTRATOR_PATH = os.path.join(os.path.dirname(__file__), "../../services/chaos_orchestrator")

def _use_orchestrator_app():
    for _k in list(sys.modules.keys()):
        if _k == "app" or _k.startswith("app."):
            del sys.modules[_k]
    if _ORCHESTRATOR_PATH not in sys.path:
        sys.path.insert(0, _ORCHESTRATOR_PATH)
    else:
        sys.path.remove(_ORCHESTRATOR_PATH)
        sys.path.insert(0, _ORCHESTRATOR_PATH)

from fastapi.testclient import TestClient


def test_load_start_preflight_is_allowed():
    _use_orchestrator_app()
    from app.main import app

    client = TestClient(app)
    response = client.options(
        "/load/start",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code in (200, 204)
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "POST" in response.headers.get("access-control-allow-methods", "")
