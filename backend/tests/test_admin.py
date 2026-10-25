from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_admin_traction_auth_failures():
    # Missing token returns 401 or 403
    resp_missing = client.get("/api/admin/traction")
    assert resp_missing.status_code in (401, 403)

    # Wrong token returns 401 or 403
    resp_wrong = client.get("/api/admin/traction", headers={"X-Admin-Token": "invalid_secret_token"})
    assert resp_wrong.status_code in (401, 403)

def test_admin_traction_success():
    from app.config import settings
    resp_auth = client.get("/api/admin/traction", headers={"X-Admin-Token": settings.ADMIN_TOKEN})
    assert resp_auth.status_code == 200
    assert "users" in resp_auth.json()
