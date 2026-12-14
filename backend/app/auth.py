"""Sign in with Atlassian (OAuth 2.0 3LO) and server-side sessions."""

import hashlib
import logging
import secrets
import time
from collections.abc import AsyncIterator
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .db import LoginSession, User, get_db

AUTHORIZE_URL = "https://auth.atlassian.com/authorize"
TOKEN_URL = "https://auth.atlassian.com/oauth/token"
PROFILE_URL = "https://api.atlassian.com/me"
RESOURCES_URL = "https://api.atlassian.com/oauth/token/accessible-resources"
SCOPES = "read:me read:jira-work read:jira-user offline_access"

SESSION_COOKIE = "session"
STATE_COOKIE = "oauth_state"

router = APIRouter(prefix="/api/auth")
log = logging.getLogger(__name__)


async def atlassian_client() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(timeout=10) as client:
        yield client


def check_origin(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Reject state-changing requests that did not come from our own frontend."""
    if request.headers.get("origin") != settings.app_url.rstrip("/"):
        raise HTTPException(403, "Invalid origin")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _site_allowed(cloud_id: str, settings: Settings) -> bool:
    return not settings.allowed_sites or cloud_id in settings.allowed_sites


def current_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    session = db.get(LoginSession, _hash(token)) if token else None
    if (
        session is None
        or session.expires_at <= time.time()
        # Checked on every request so that tightening the list ends old sessions.
        or not _site_allowed(session.user.cloud_id, settings)
    ):
        raise HTTPException(401, "Not signed in")
    return session.user


def _redirect_uri(settings: Settings) -> str:
    return f"{settings.app_url.rstrip('/')}/api/auth/callback"


def _cookie_options(settings: Settings) -> dict:
    return {
        "httponly": True,
        "samesite": "lax",
        "secure": settings.app_url.startswith("https://"),
    }


def _fail(settings: Settings, code: str) -> RedirectResponse:
    response = RedirectResponse(f"{settings.app_url.rstrip('/')}/?error={code}", 302)
    response.delete_cookie(STATE_COOKIE)
    return response


@router.get("/login")
def login(settings: Settings = Depends(get_settings)) -> RedirectResponse:
    if not settings.atlassian_client_id or not settings.atlassian_client_secret:
        return _fail(settings, "not_configured")
    state = secrets.token_urlsafe(32)
    query = urlencode(
        {
            "audience": "api.atlassian.com",
            "client_id": settings.atlassian_client_id,
            "scope": SCOPES,
            "redirect_uri": _redirect_uri(settings),
            "state": state,
            "response_type": "code",
            "prompt": "consent",
        }
    )
    response = RedirectResponse(f"{AUTHORIZE_URL}?{query}", 302)
    response.set_cookie(STATE_COOKIE, state, max_age=600, **_cookie_options(settings))
    return response


@router.get("/callback")
async def callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    settings: Settings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(atlassian_client),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    expected = request.cookies.get(STATE_COOKIE, "")
    if not expected or not secrets.compare_digest(state.encode(), expected.encode()):
        return _fail(settings, "invalid_state")
    if error or not code:
        return _fail(settings, "access_denied")

    try:
        token_response = await client.post(
            TOKEN_URL,
            json={
                "grant_type": "authorization_code",
                "client_id": settings.atlassian_client_id,
                "client_secret": settings.atlassian_client_secret,
                "code": code,
                "redirect_uri": _redirect_uri(settings),
            },
        )
        token_response.raise_for_status()
        tokens = token_response.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        profile_response = await client.get(PROFILE_URL, headers=headers)
        profile_response.raise_for_status()
        profile = profile_response.json()

        resources_response = await client.get(RESOURCES_URL, headers=headers)
        resources_response.raise_for_status()
        jira_sites = [
            r
            for r in resources_response.json()
            if any("jira" in scope for scope in r.get("scopes", []))
        ]
        account_id = profile["account_id"]
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        # Log the type only: request details can contain the client secret.
        log.warning("Atlassian sign-in failed: %s", type(exc).__name__)
        return _fail(settings, "atlassian_failed")

    if not jira_sites:
        return _fail(settings, "no_jira_site")
    # The first allowed site is used; there is no site picker yet.
    site = next((s for s in jira_sites if _site_allowed(s.get("id"), settings)), None)
    if site is None:
        return _fail(settings, "site_not_allowed")

    fernet = Fernet(settings.token_encryption_key)
    refresh = tokens.get("refresh_token")
    user = db.scalar(select(User).where(User.account_id == account_id))
    if user is None:
        user = User(account_id=account_id)
        db.add(user)
    user.name = profile.get("name") or "Jira user"
    user.avatar_url = profile.get("picture")
    user.cloud_id = site["id"]
    user.site_name = site.get("name", "")
    user.site_url = site.get("url", "")
    user.access_token = fernet.encrypt(tokens["access_token"].encode()).decode()
    user.refresh_token = fernet.encrypt(refresh.encode()).decode() if refresh else None
    user.token_expires_at = int(time.time()) + int(tokens.get("expires_in", 3600))
    db.flush()

    session_token = secrets.token_urlsafe(32)
    max_age = settings.session_hours * 3600
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= time.time()))
    db.add(
        LoginSession(
            token_hash=_hash(session_token),
            user_id=user.id,
            expires_at=int(time.time()) + max_age,
        )
    )
    db.commit()

    response = RedirectResponse(f"{settings.app_url.rstrip('/')}/chat", 302)
    response.delete_cookie(STATE_COOKIE)
    response.set_cookie(
        SESSION_COOKIE, session_token, max_age=max_age, **_cookie_options(settings)
    )
    return response


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {
        "name": user.name,
        "avatarUrl": user.avatar_url,
        "site": {"name": user.site_name, "url": user.site_url},
    }


@router.post("/logout", status_code=204, dependencies=[Depends(check_origin)])
def logout(request: Request, db: Session = Depends(get_db)) -> Response:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == _hash(token)))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE)
    return response
