from tests.conftest import API, PASSWORD


def _register(client, email="alex@example.com", **over):
    body = {"name": "Alex", "email": email, "password": PASSWORD, **over}
    return client.post(f"{API}/auth/register", json=body)


def test_register_success_and_password_not_returned(client):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alex@example.com"
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_email_rejected_case_insensitive(client):
    assert _register(client).status_code == 201
    assert _register(client).status_code == 409
    assert _register(client, email="ALEX@Example.com").status_code == 409


def test_register_validation(client):
    assert _register(client, password="short").status_code == 422
    assert _register(client, email="not-an-email").status_code == 422
    assert _register(client, name="   ").status_code == 422
    assert _register(client, email="b@example.com", password="x" * 80).status_code == 422


def test_login_success_returns_bearer_token(client):
    _register(client)
    r = client.post(f"{API}/auth/login", json={"email": "alex@example.com", "password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer" and r.json()["access_token"]


def test_login_invalid_credentials_do_not_reveal_account_existence(client):
    _register(client)
    wrong_pw = client.post(f"{API}/auth/login", json={"email": "alex@example.com", "password": "nope-nope-nope"})
    unknown = client.post(f"{API}/auth/login", json={"email": "ghost@example.com", "password": "nope-nope-nope"})
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json()


def test_login_email_is_normalized(client):
    _register(client)
    r = client.post(f"{API}/auth/login", json={"email": " ALEX@example.com ", "password": PASSWORD})
    assert r.status_code == 200


def test_protected_routes_reject_missing_token(client):
    for method, path in [("get", "/projects"), ("post", "/projects"), ("get", "/dashboard/summary"),
                         ("get", "/auth/me"), ("post", "/auth/logout"),
                         ("get", "/tasks/00000000-0000-0000-0000-000000000000")]:
        r = getattr(client, method)(f"{API}{path}")
        assert r.status_code == 401, (method, path)


def test_protected_routes_reject_invalid_and_expired_tokens(client):
    import jwt
    from datetime import datetime, timedelta, timezone
    from app.core.config import get_settings
    s = get_settings()
    r = client.get(f"{API}/projects", headers={"Authorization": "Bearer garbage"})
    assert r.status_code == 401
    forged = jwt.encode({"sub": "00000000-0000-0000-0000-000000000000",
                         "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                        "wrong-secret-wrong-secret", algorithm="HS256")
    assert client.get(f"{API}/projects", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    expired = jwt.encode({"sub": "00000000-0000-0000-0000-000000000000",
                          "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         s.JWT_SECRET_KEY, algorithm=s.JWT_ALGORITHM)
    assert client.get(f"{API}/projects", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_token_for_unknown_user_rejected(client):
    from app.core.security import create_access_token
    import uuid
    t = create_access_token(uuid.uuid4())
    assert client.get(f"{API}/projects", headers={"Authorization": f"Bearer {t}"}).status_code == 401


def test_me_and_logout(owner):
    me = owner.get("/auth/me")
    assert me.status_code == 200 and me.json()["email"] == owner.email
    out = owner.post("/auth/logout")
    assert out.status_code == 200
    # Stateless JWT: logout does not revoke the token server-side (documented limitation).
    assert owner.get("/auth/me").status_code == 200


def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["database"] == "up"
