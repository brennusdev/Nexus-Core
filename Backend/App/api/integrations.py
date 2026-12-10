import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from fastapi import APIRouter, Depends, HTTPException, status, Request as FastAPIRequest
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import App.core.config as config
from App.api.auth import get_current_user
from App.core.database import get_db
from App.models.advanced import IntegrationConnection, Notification
from App.models.user import User
from App.services import auth_service
from App.services.integration_token_service import decrypt_token, encrypt_token
from App.services.redis_service import is_redis_available


router = APIRouter(tags=["Integrations"])


class GitHubRepositoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    private: bool = False


class AIChat(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class NotificationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=4000)
    kind: str = Field(default="info", max_length=50)


def github_request(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        f"https://api.github.com{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "Nexus-Core",
        },
    )
    try:
        with urlopen(request, timeout=15) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("message")
        except Exception:
            detail = "GitHub API error"
        raise HTTPException(status_code=exc.code, detail=detail) from exc
    except URLError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="GitHub indisponivel.") from exc


@router.get("/integrations/github/config")
def github_config() -> dict:
    return {
        "configured": bool(
            config.GITHUB_CLIENT_ID
            and config.GITHUB_CLIENT_SECRET
            and config.GITHUB_REDIRECT_URI
        )
    }


@router.get("/integrations/github/status")
def github_integration_status(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "github",
    ).first()
    return {
        "configured": bool(
            config.GITHUB_CLIENT_ID
            and config.GITHUB_CLIENT_SECRET
            and config.GITHUB_REDIRECT_URI
        ),
        "connected": bool(connection and connection.access_token),
    }


@router.get("/integrations/github/authorize")
def github_authorize(user: User = Depends(get_current_user)) -> dict:
    if not config.GITHUB_CLIENT_ID or not config.GITHUB_CLIENT_SECRET or not config.GITHUB_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub OAuth nao configurado.")
    state = auth_service.create_action_token(user.id, "github-oauth", expires_minutes=10)
    query = urlencode({
        "client_id": config.GITHUB_CLIENT_ID,
        "redirect_uri": config.GITHUB_REDIRECT_URI,
        "scope": "repo",
        "state": state,
    })
    return {"authorize_url": f"https://github.com/login/oauth/authorize?{query}"}


@router.get("/integrations/github/callback")
def github_callback(code: str, state: str, db: Session = Depends(get_db)) -> RedirectResponse:
    payload = auth_service.decode_access_token(state)
    if not payload or payload.get("purpose") != "github-oauth":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Estado OAuth invalido ou expirado.")
    subject = payload.get("sub")
    user = db.query(User).filter(User.id == int(subject)).first() if isinstance(subject, str) and subject.isdigit() else None
    if not user or not config.GITHUB_CLIENT_ID or not config.GITHUB_CLIENT_SECRET:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Configuracao GitHub OAuth invalida.")
    form = urlencode({
        "client_id": config.GITHUB_CLIENT_ID,
        "client_secret": config.GITHUB_CLIENT_SECRET,
        "code": code,
        "redirect_uri": config.GITHUB_REDIRECT_URI,
    }).encode("utf-8")
    request = Request(
        "https://github.com/login/oauth/access_token",
        data=form,
        method="POST",
        headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Nexus-Core"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            token_data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Falha ao conectar ao GitHub.") from exc
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub nao concedeu um token.")
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "github",
    ).first()
    if not connection:
        connection = IntegrationConnection(user_id=user.id, provider="github")
        db.add(connection)
    connection.access_token = encrypt_token(access_token)
    connection.scopes = token_data.get("scope")
    connection.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    frontend_base_url = config.FRONTEND_BASE_URL.rstrip("/") or config.CORS_ORIGINS[0]
    return RedirectResponse(
        f"{frontend_base_url}/app.html?app=project-generator&github_connected=1",
        status_code=302,
    )


@router.post("/integrations/github/repositories")
def create_github_repository(
    payload: GitHubRepositoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "github",
    ).first()
    token = decrypt_token(connection.access_token) if connection and connection.access_token else config.GITHUB_TOKEN
    if not token:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub nao configurado.")
    result = github_request(
        "POST",
        "/user/repos",
        token,
        {"name": payload.name, "description": payload.description, "private": payload.private},
    )
    return {
        "id": result.get("id"),
        "name": result.get("name"),
        "html_url": result.get("html_url"),
        "clone_url": result.get("clone_url"),
    }


@router.get("/integrations/music/config")
def music_config(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    configured = bool(config.SPOTIFY_CLIENT_ID and config.SPOTIFY_CLIENT_SECRET)
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "spotify",
    ).first()
    return {
        "provider": "spotify",
        "configured": configured,
        "connected": bool(connection),
        "provider_user_id": connection.provider_user_id if connection else None,
        "authorize_url": (
            f"/integrations/music/authorize"
            if configured
            else None
        ),
    }


@router.get("/integrations/music/authorize")
def music_authorize(user: User = Depends(get_current_user)) -> dict:
    if not config.SPOTIFY_CLIENT_ID or not config.SPOTIFY_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Spotify OAuth nao configurado.")
    state = auth_service.create_action_token(user.id, "spotify-oauth", expires_minutes=10)
    query = urlencode({
        "response_type": "code",
        "client_id": config.SPOTIFY_CLIENT_ID,
        "redirect_uri": config.SPOTIFY_REDIRECT_URI,
        "scope": "user-read-private user-read-email playlist-read-private playlist-read-collaborative user-read-playback-state",
        "state": state,
    })
    return {"authorize_url": f"https://accounts.spotify.com/authorize?{query}"}


@router.get("/integrations/music/callback")
def music_callback(code: str, state: str, db: Session = Depends(get_db)) -> RedirectResponse:
    payload = auth_service.decode_access_token(state)
    if not payload or payload.get("purpose") != "spotify-oauth":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Estado OAuth invalido ou expirado.")
    subject = payload.get("sub")
    user = db.query(User).filter(User.id == int(subject)).first() if isinstance(subject, str) and subject.isdigit() else None
    if not user or not config.SPOTIFY_CLIENT_ID or not config.SPOTIFY_CLIENT_SECRET:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Configuracao Spotify OAuth invalida.")

    import base64
    basic = base64.b64encode(
        f"{config.SPOTIFY_CLIENT_ID}:{config.SPOTIFY_CLIENT_SECRET}".encode("utf-8")
    ).decode("ascii")
    form = urlencode({
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": config.SPOTIFY_REDIRECT_URI,
    }).encode("utf-8")
    request = Request(
        "https://accounts.spotify.com/api/token",
        data=form,
        method="POST",
        headers={
            "Authorization": f"Basic {basic}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    try:
        with urlopen(request, timeout=15) as response:
            token_data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Falha ao conectar ao Spotify.") from exc
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Spotify nao concedeu um token.")

    me_request = Request(
        "https://api.spotify.com/v1/me",
        headers={"Authorization": f"Bearer {access_token}", "User-Agent": "Nexus-Core"},
    )
    provider_user_id = None
    try:
        with urlopen(me_request, timeout=15) as response:
            provider_user_id = json.loads(response.read().decode("utf-8")).get("id")
    except (HTTPError, URLError):
        provider_user_id = None

    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "spotify",
    ).first()
    if not connection:
        connection = IntegrationConnection(user_id=user.id, provider="spotify")
        db.add(connection)
    connection.provider_user_id = provider_user_id
    connection.access_token = encrypt_token(access_token)
    refresh_token = token_data.get("refresh_token")
    connection.refresh_token = encrypt_token(refresh_token) if refresh_token else None
    connection.scopes = token_data.get("scope")
    connection.expires_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(seconds=int(token_data.get("expires_in", 3600)))
    )
    connection.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    frontend_base_url = config.FRONTEND_BASE_URL.rstrip("/") or config.CORS_ORIGINS[0]
    return RedirectResponse(
        f"{frontend_base_url}/music.html?spotify_connected=1",
        status_code=302,
    )


@router.delete("/integrations/music")
def disconnect_music(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id,
        IntegrationConnection.provider == "spotify",
    ).first()
    if connection:
        db.delete(connection)
        db.commit()
    return {"connected": False}


@router.get("/integrations/redis/health")
def redis_health() -> dict:
    if not config.REDIS_URL:
        return {"status": "not_configured", "configured": False}
    status_value = "up" if is_redis_available(config.REDIS_URL) else "down"
    return {"status": status_value, "configured": True}


@router.get("/integrations/status")
def integration_status(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    connections = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == user.id
    ).all()
    providers = {"spotify", "github"}
    providers.update(connection.provider for connection in connections)
    return [
        {
            "provider": provider,
            "connected": any(connection.provider == provider for connection in connections),
            "expires_at": next(
                (
                    connection.expires_at.isoformat()
                    for connection in connections
                    if connection.provider == provider
                ),
                None,
            ),
        }
        for provider in sorted(providers)
    ]


@router.post("/integrations/webhooks/github")
async def github_webhook(request: FastAPIRequest) -> dict:
    raw = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not config.GITHUB_WEBHOOK_SECRET:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Webhook do GitHub não configurado.")
    expected = "sha256=" + hmac.new(
        config.GITHUB_WEBHOOK_SECRET.encode("utf-8"),
        raw,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Assinatura do webhook inválida.")
    payload = json.loads(raw.decode("utf-8"))
    return {
        "received": True,
        "event": request.headers.get("X-GitHub-Event", "unknown"),
        "delivery": request.headers.get("X-GitHub-Delivery"),
        "repository": payload.get("repository", {}).get("full_name"),
    }


@router.post("/integrations/notifications/test")
def test_external_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    sent = []
    message = "Nexus Core: teste de integração de notificações."
    for provider, url in (
        ("slack", config.SLACK_WEBHOOK_URL),
        ("discord", config.DISCORD_WEBHOOK_URL),
    ):
        if not url:
            continue
        body = json.dumps({"text": message}).encode("utf-8") if provider == "slack" else json.dumps({"content": message}).encode("utf-8")
        webhook_request = Request(
            url,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(webhook_request, timeout=10) as response:
                if 200 <= response.status < 300:
                    sent.append(provider)
        except (HTTPError, URLError):
            continue
    if sent:
        db.add(Notification(
            user_id=user.id,
            title="Integração testada",
            message=f"Notificação enviada para: {', '.join(sent)}.",
            kind="success",
        ))
        db.commit()
    return {"sent": sent}


@router.post("/ai/chat")
def ai_chat(payload: AIChat, user: User = Depends(get_current_user)) -> dict:
    if not config.AI_API_KEY or not config.AI_API_URL:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="IA nao configurada.")
    body = json.dumps({
        "model": config.AI_MODEL,
        "messages": [{"role": "user", "content": payload.message}],
        "temperature": 0.5,
    }).encode("utf-8")
    request = Request(
        config.AI_API_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {config.AI_API_KEY}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        return {"message": content}
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail="Provedor de IA recusou a solicitacao.") from exc
    except URLError as exc:
        raise HTTPException(status_code=502, detail="Provedor de IA indisponivel.") from exc


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    items = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return [{"id": item.id, "title": item.title, "message": item.message, "kind": item.kind, "read": bool(item.read), "created_at": item.created_at} for item in items]


@router.post("/notifications")
def create_notification(payload: NotificationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    item = Notification(user_id=user.id, title=payload.title, message=payload.message, kind=payload.kind)
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "title": item.title, "message": item.message, "kind": item.kind, "read": False}
