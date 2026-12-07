import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-only-signing-key-with-at-least-32-characters"
os.environ["ALGORITHM"] = "HS256"
os.environ["ENVIRONMENT"] = "test"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from App.core.database import Base, get_db
from App.main import app
from App.models.session import AuthSession
from App.models.user import User
from App.services.auth_service import verify_password


def test_authentication_flow_and_protected_current_user():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            registration = client.post(
                "/auth/register",
                json={
                    "name": "Pessoa Nexus",
                    "email": "pessoa@example.com",
                    "password": "senha-segura-123",
                },
            )
            assert registration.status_code == 201
            assert "password" not in registration.json()

            with test_session() as db:
                user = db.query(User).filter_by(email="pessoa@example.com").one()
                assert user.password != "senha-segura-123"
                assert verify_password("senha-segura-123", user.password)

            duplicate = client.post(
                "/auth/register",
                json={
                    "name": "Pessoa Nexus",
                    "email": "pessoa@example.com",
                    "password": "senha-segura-123",
                },
            )
            assert duplicate.status_code == 409

            login = client.post(
                "/auth/login",
                json={"email": "pessoa@example.com", "password": "senha-segura-123"},
                headers={"User-Agent": "Nexus Test Chrome/1.0"},
            )
            assert login.status_code == 200
            token_response = login.json()
            token = token_response["access_token"]
            refresh_token = token_response["refresh_token"]
            with test_session() as db:
                auth_session = db.query(AuthSession).one()
                assert auth_session.refresh_token_hash != refresh_token
                assert len(auth_session.refresh_token_hash) == 64
                assert auth_session.refresh_expires_at is not None
                assert auth_session.user_agent == "Nexus Test Chrome/1.0"

            current_user = client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert current_user.status_code == 200
            assert current_user.json()["email"] == "pessoa@example.com"

            other_login = client.post(
                "/auth/login",
                json={"email": "pessoa@example.com", "password": "senha-segura-123"},
                headers={"User-Agent": "Nexus Test Firefox/2.0"},
            )
            assert other_login.status_code == 200
            other_token = other_login.json()["access_token"]
            first_sessions = client.get(
                "/auth/sessions",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert first_sessions.status_code == 200
            assert {
                session["user_agent"]: session["is_current"]
                for session in first_sessions.json()
            } == {
                "Nexus Test Chrome/1.0": True,
                "Nexus Test Firefox/2.0": False,
            }
            other_sessions = client.get(
                "/auth/sessions",
                headers={"Authorization": f"Bearer {other_token}"},
            )
            assert {
                session["user_agent"]: session["is_current"]
                for session in other_sessions.json()
            } == {
                "Nexus Test Chrome/1.0": False,
                "Nexus Test Firefox/2.0": True,
            }

            rotated = client.post("/auth/refresh", json={"refresh_token": refresh_token})
            assert rotated.status_code == 200
            rotated_tokens = rotated.json()
            assert rotated_tokens["refresh_token"] != refresh_token
            assert client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {rotated_tokens['access_token']}"},
            ).status_code == 200

            replay = client.post("/auth/refresh", json={"refresh_token": refresh_token})
            assert replay.status_code == 401
            assert client.get(
                "/auth/me",
                headers={"Authorization": f"Bearer {rotated_tokens['access_token']}"},
            ).status_code == 401

            assert client.get("/auth/me").status_code == 401
            assert client.get(
                "/auth/me",
                headers={"Authorization": "Bearer invalid-token"},
            ).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_registration_rejects_password_over_bcrypt_byte_limit():
    response = TestClient(app).post(
        "/auth/register",
        json={
            "name": "Pessoa Nexus",
            "email": "pessoa@example.com",
            "password": "a" * 73,
        },
    )
    assert response.status_code == 422


def test_root_version_health_and_cors_endpoints(monkeypatch):
    import App.main as main_module

    monkeypatch.setattr(main_module, "REDIS_URL", "")
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json() == {
            "project": "Nexus Core",
            "version": app.version,
            "status": "running",
        }
        assert root.headers["X-Request-ID"]

        version = client.get("/version")
        assert version.status_code == 200
        assert version.json()["project"] == "Nexus Core API"
        assert version.json()["version"] == app.version
        assert version.json()["environment"] == "test"

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {
            "status": "healthy",
            "database": "up",
            "redis": "not_configured",
        }

        preflight = client.options(
            "/auth/login",
            headers={
                "Origin": "http://localhost:5500",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "http://localhost:5500"


def test_health_returns_unavailable_when_configured_redis_is_down(monkeypatch):
    import App.main as main_module

    monkeypatch.setattr(main_module, "REDIS_URL", "redis://redis.example:6379/0")
    monkeypatch.setattr(main_module, "is_redis_available", lambda _url: False)

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded",
        "database": "up",
        "redis": "down",
    }


def test_account_profile_password_sessions_totp_and_delete():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            assert client.post("/auth/register", json={
                "name": "Conta Segura",
                "email": "conta@example.com",
                "password": "senha-atual-123",
            }).status_code == 201
            login = client.post("/auth/login", json={
                "email": "conta@example.com",
                "password": "senha-atual-123",
            })
            assert login.status_code == 200
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            profile = client.patch("/auth/me", headers=headers, json={
                "name": "Conta Atualizada",
                "bio": "Perfil persistente",
            })
            assert profile.status_code == 200
            assert profile.json()["bio"] == "Perfil persistente"

            setup = client.post("/auth/2fa/setup", headers=headers)
            assert setup.status_code == 200
            secret = setup.json()["secret"]
            from App.services.totp_service import generate_code
            code = generate_code(secret)
            assert client.post("/auth/2fa/enable", headers=headers, json={"code": code}).status_code == 204

            assert client.post("/auth/login", json={
                "email": "conta@example.com",
                "password": "senha-atual-123",
            }).status_code == 401
            totp_login = client.post("/auth/login", json={
                "email": "conta@example.com",
                "password": "senha-atual-123",
                "totp_code": generate_code(secret),
            })
            assert totp_login.status_code == 200

            assert client.post("/auth/password/change", headers=headers, json={
                "current_password": "senha-atual-123",
                "new_password": "nova-senha-123",
            }).status_code == 204
            assert client.get("/auth/me", headers=headers).status_code == 401

            relogin = client.post("/auth/login", json={
                "email": "conta@example.com",
                "password": "nova-senha-123",
                "totp_code": generate_code(secret),
            })
            assert relogin.status_code == 200
            new_headers = {"Authorization": f"Bearer {relogin.json()['access_token']}"}

            assert client.request("DELETE", "/auth/account", headers=new_headers, json={
                "password": "nova-senha-123",
            }).status_code == 204
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
