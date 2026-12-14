from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import auth
from app.config import get_settings
from app.db import Base, LoginSession, User, engine
from app.main import app

ORIGIN = {"Origin": "http://localhost:3000"}
JIRA_SITE = {
    "id": "cloud-1",
    "name": "acme",
    "url": "https://acme.atlassian.net",
    "scopes": ["read:jira-work"],
}


@pytest.fixture
def atlassian():
    """Fake Atlassian. Tests change these values to simulate failures."""
    state = {"sites": [JIRA_SITE], "token_status": 200}

    def handle(request: httpx.Request) -> httpx.Response:
        if str(request.url) == auth.TOKEN_URL:
            body = {"access_token": "at", "refresh_token": "rt", "expires_in": 3600}
            return httpx.Response(state["token_status"], json=body)
        if str(request.url) == auth.PROFILE_URL:
            return httpx.Response(200, json={"account_id": "a1", "name": "Sam"})
        return httpx.Response(200, json=state["sites"])

    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as c:
            yield c

    app.dependency_overrides[auth.atlassian_client] = override
    yield state
    app.dependency_overrides.clear()


@pytest.fixture
def client(atlassian):
    Base.metadata.drop_all(engine)
    with TestClient(app, follow_redirects=False) as c:
        yield c


def sign_in(client, **params):
    location = client.get("/api/auth/login").headers["location"]
    state = parse_qs(urlparse(location).query)["state"][0]
    query = {"code": "abc", "state": state, **params}
    return client.get("/api/auth/callback", params=query)


def chat(client, headers=ORIGIN, content="show my bugs"):
    body = {"messages": [{"role": "user", "content": content}]}
    return client.post("/api/chat", json=body, headers=headers)


def test_sign_in_creates_session_and_encrypts_tokens(client):
    response = sign_in(client)
    assert response.headers["location"] == "http://localhost:3000/chat"
    assert "HttpOnly" in response.headers["set-cookie"]
    assert client.get("/api/auth/me").json() == {
        "name": "Sam",
        "avatarUrl": None,
        "site": {"name": "acme", "url": "https://acme.atlassian.net"},
    }
    with Session(engine) as db:
        user = db.scalar(select(User))
        assert user.access_token != "at" and user.refresh_token != "rt"
        assert db.scalar(select(LoginSession)).token_hash != client.cookies["session"]


def test_login_requests_consent_with_state(client):
    location = client.get("/api/auth/login").headers["location"]
    query = parse_qs(urlparse(location).query)
    assert location.startswith(auth.AUTHORIZE_URL)
    assert query["redirect_uri"] == ["http://localhost:3000/api/auth/callback"]
    assert query["state"][0] == client.cookies["oauth_state"]


@pytest.mark.parametrize(
    "params,error",
    [({"state": "wrong"}, "invalid_state"), ({"error": "access_denied"}, "access_denied")],
)
def test_rejected_callback(client, params, error):
    response = sign_in(client, **params)
    assert response.headers["location"].endswith(f"?error={error}")
    assert client.get("/api/auth/me").status_code == 401


def test_no_jira_site(client, atlassian):
    atlassian["sites"] = []
    assert sign_in(client).headers["location"].endswith("?error=no_jira_site")


def allow(monkeypatch, cloud_ids):
    monkeypatch.setattr(get_settings(), "allowed_cloud_ids", cloud_ids)


def test_other_sites_are_rejected(client, monkeypatch):
    allow(monkeypatch, "someone-else")
    assert sign_in(client).headers["location"].endswith("?error=site_not_allowed")
    assert client.get("/api/auth/me").status_code == 401


def test_allowed_site_is_chosen_among_several(client, atlassian, monkeypatch):
    atlassian["sites"] = [{**JIRA_SITE, "id": "other", "name": "other"}, JIRA_SITE]
    allow(monkeypatch, "cloud-1, cloud-2")
    sign_in(client)
    assert client.get("/api/auth/me").json()["site"]["name"] == "acme"


def test_existing_session_ends_when_site_is_no_longer_allowed(client, monkeypatch):
    sign_in(client)
    allow(monkeypatch, "someone-else")
    assert client.get("/api/auth/me").status_code == 401
    assert chat(client).status_code == 401


def test_token_exchange_failure(client, atlassian):
    atlassian["token_status"] = 400
    assert sign_in(client).headers["location"].endswith("?error=atlassian_failed")


def test_expired_session(client):
    sign_in(client)
    with Session(engine) as db:
        db.execute(update(LoginSession).values(expires_at=0))
        db.commit()
    assert client.get("/api/auth/me").status_code == 401


def test_logout_ends_session_server_side(client):
    sign_in(client)
    token = client.cookies["session"]
    assert client.post("/api/auth/logout", headers=ORIGIN).status_code == 204
    client.cookies.set("session", token)
    assert client.get("/api/auth/me").status_code == 401


def test_chat_requires_session(client):
    assert chat(client).status_code == 401


def test_chat_streams_mock_reply(client):
    sign_in(client)
    response = chat(client)
    assert response.status_code == 200
    assert response.text.startswith("Mock reply")
    assert "show my bugs" in response.text


def test_chat_rejects_foreign_origin_and_bad_input(client):
    sign_in(client)
    assert chat(client, headers={"Origin": "https://evil.example"}).status_code == 403
    assert chat(client, content="").status_code == 422
