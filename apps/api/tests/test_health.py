from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness():
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_security_headers_on_every_response():
    """Phase 6H (ZAP baseline): browser features off; resources only for our own pages."""
    for path in ("/health/live", "/widget/v1/frame.js", "/does-not-exist"):
        response = client.get(path)
        assert "camera=()" in response.headers["permissions-policy"], path
        assert response.headers["cross-origin-resource-policy"] == "same-origin", path
    loader = client.get("/widget/v1/loader.js")
    assert loader.headers["cross-origin-resource-policy"] == "cross-origin"


def test_health_endpoints_answer_head_requests():
    """Phase 6H: uptime monitors often use HEAD; it must not be 405 (a false "down")."""
    assert client.head("/health/live").status_code == 200
    assert client.head("/health/ready").status_code in (200, 503)
