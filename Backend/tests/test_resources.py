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


def test_authenticated_resource_crud_and_user_isolation():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    sessions = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            first = client.post("/auth/register", json={"name": "First User", "email": "first@example.com", "password": "password1"})
            second = client.post("/auth/register", json={"name": "Second User", "email": "second@example.com", "password": "password2"})
            token = client.post("/auth/login", json={"email": "first@example.com", "password": "password1"}).json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            created = client.post("/tasks", headers=headers, json={"title": "Ship phase 2", "description": "Backend", "completed": False})
            assert created.status_code == 201
            task_id = created.json()["id"]
            assert created.json()["user_id"] == first.json()["id"]
            assert client.get("/tasks", headers=headers).json()[0]["title"] == "Ship phase 2"
            assert client.patch(f"/tasks/{task_id}", headers=headers, json={"completed": True}).json()["completed"] is True
            assert client.delete(f"/tasks/{task_id}", headers=headers).status_code == 204

            other_token = client.post("/auth/login", json={"email": "second@example.com", "password": "password2"}).json()["access_token"]
            other_headers = {"Authorization": f"Bearer {other_token}"}
            foreign = client.post("/goals", headers=other_headers, json={"title": "Private goal"})
            assert client.get(f"/goals/{foreign.json()['id']}", headers=headers).status_code == 404
            assert client.post("/notes", json={"title": "No auth", "content": "secret"}).status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
