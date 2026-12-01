"""Test configuration. Uses an isolated in-memory SQLite database (never Neon/production)."""
import os

# Default: isolated in-memory SQLite. To run against PostgreSQL set TEST_DATABASE_URL to a
# DEDICATED, disposable database whose name contains "test" (tables are dropped between tests).
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")
if not TEST_DB_URL.startswith("sqlite") and "test" not in TEST_DB_URL.rsplit("/", 1)[-1].lower():
    raise RuntimeError("Refusing to run tests: TEST_DATABASE_URL database name must contain 'test'.")

os.environ.update(
    APP_ENV="test",
    DATABASE_URL=TEST_DB_URL,
    JWT_SECRET_KEY="test-secret-key-not-for-production-use",
    JWT_ALGORITHM="HS256",
    ACCESS_TOKEN_EXPIRE_MINUTES="30",
    CORS_ORIGINS="http://localhost:3000",
    LOG_LEVEL="WARNING",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

API = "/api/v1"
PASSWORD = "correct-horse-battery"


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


class Actor:
    def __init__(self, client: TestClient, name: str):
        self.client = client
        self.name = name
        self.email = f"{name.lower()}@example.com"
        r = client.post(f"{API}/auth/register", json={"name": name, "email": self.email, "password": PASSWORD})
        assert r.status_code == 201, r.text
        self.id = r.json()["id"]
        r = client.post(f"{API}/auth/login", json={"email": self.email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        self.token = r.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def get(self, path, **kw):
        return self.client.get(f"{API}{path}", headers=self.headers, **kw)

    def post(self, path, json=None):
        return self.client.post(f"{API}{path}", headers=self.headers, json=json)

    def put(self, path, json=None):
        return self.client.put(f"{API}{path}", headers=self.headers, json=json)

    def delete(self, path):
        return self.client.delete(f"{API}{path}", headers=self.headers)


@pytest.fixture
def make_user(client):
    def _make(name: str) -> Actor:
        return Actor(client, name)
    return _make


@pytest.fixture
def owner(make_user):
    return make_user("Owner")


@pytest.fixture
def member(make_user):
    return make_user("Member")


@pytest.fixture
def assignee(make_user):
    return make_user("Assignee")


@pytest.fixture
def stranger(make_user):
    return make_user("Stranger")


@pytest.fixture
def project(owner, member, assignee):
    """Project owned by Owner with Member and Assignee as explicit members."""
    r = owner.post("/projects", {"name": "Website Redesign", "description": "d"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    for u in (member, assignee):
        assert owner.post(f"/projects/{pid}/members", {"user_id": u.id}).status_code == 201
    return pid


@pytest.fixture
def make_task(project):
    def _make(actor, **overrides):
        body = {"title": "Build login page", **overrides}
        r = actor.post(f"/projects/{project}/tasks", body)
        assert r.status_code == 201, r.text
        return r.json()
    return _make
