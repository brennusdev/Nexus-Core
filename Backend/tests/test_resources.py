import os
from uuid import uuid4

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

            other_token = client.post("/auth/login", json={"email": "second@example.com", "password": "password2"}).json()["access_token"]
            other_headers = {"Authorization": f"Bearer {other_token}"}

            resources = [
                ("tasks", {"title": "Ship phase 2", "description": "Backend", "completed": False}, {"completed": True}),
                ("goals", {"title": "Private goal", "description": "{}", "completed": False}, {"completed": True}),
                ("notes", {"title": "Design note", "content": "Important"}, {"content": "Updated"}),
                ("projects", {"name": "Nexus", "description": "{}"}, {"description": "{\"templateId\":\"fastapi\"}"}),
            ]
            for resource, create_payload, update_payload in resources:
                created = client.post(f"/{resource}", headers=headers, json=create_payload)
                assert created.status_code == 201
                item_id = created.json()["id"]
                assert created.json()["user_id"] == first.json()["id"]
                assert client.get(f"/{resource}", headers=headers).json()
                assert client.get(f"/{resource}/{item_id}", headers=headers).status_code == 200
                assert client.patch(
                    f"/{resource}/{item_id}", headers=headers, json=update_payload
                ).status_code == 200
                assert client.get(f"/{resource}", headers=other_headers).json() == []
                assert client.get(f"/{resource}/{item_id}", headers=other_headers).status_code == 404
                assert client.patch(
                    f"/{resource}/{item_id}", headers=other_headers, json=update_payload
                ).status_code == 404
                assert client.delete(
                    f"/{resource}/{item_id}", headers=other_headers
                ).status_code == 404
                assert client.delete(f"/{resource}/{item_id}", headers=headers).status_code == 204
                assert client.get(f"/{resource}/{item_id}", headers=headers).status_code == 404

            assert client.post("/notes", json={"title": "No auth", "content": "secret"}).status_code == 401

            import_id = str(uuid4())
            import_payload = {
                "client_id": import_id,
                "records": [
                    {"title": "Imported one", "completed": False},
                    {"title": "Imported two", "completed": True},
                ],
            }
            imported = client.post("/migration/tasks", headers=headers, json=import_payload)
            assert imported.status_code == 200
            assert imported.json() == {"imported": True, "count": 2}
            repeated = client.post("/migration/tasks", headers=headers, json=import_payload)
            assert repeated.status_code == 200
            assert repeated.json() == {"imported": False, "count": 0}
            assert len(client.get("/tasks", headers=headers).json()) == 2
            assert client.post(
                "/migration/tasks",
                headers=other_headers,
                json={**import_payload, "records": [{"title": "Other user's import"}]},
            ).json() == {"imported": True, "count": 1}
            assert len(client.get("/tasks", headers=other_headers).json()) == 1

            invalid_import = client.post(
                "/migration/notes",
                headers=headers,
                json={
                    "client_id": str(uuid4()),
                    "records": [{"title": "Missing content"}],
                },
            )
            assert invalid_import.status_code == 422
            assert client.get("/notes", headers=headers).json() == []
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
