import sqlite3
from types import SimpleNamespace

import pytest

from tracker import create_app
from tracker.db import open_database
from tracker.services.users import create_user

PASSWORD = "test-password"


class Person:
    """Someone signed in through the real sign-in endpoint."""

    def __init__(self, app, name, role):
        db = open_database(app.config["DB_FILE"])
        email = f"{name.lower()}@test.dev"
        self.id = create_user(db, name, email, PASSWORD, role)
        db.close()
        self.name = name
        self.browser = app.test_client()
        response = self.browser.post("/api/session", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200

    def call(self, method, path, body=None):
        response = self.browser.open(f"/api{path}", method=method, json=body)
        return SimpleNamespace(status=response.status_code, text=response.text, body=response.get_json(silent=True))

    def get(self, path):
        response = self.call("GET", path)
        assert response.status == 200, response.text
        return response.body


class World:
    """An empty database with one project, a manager and a member on it, and an outsider who is not."""

    def __init__(self, app):
        self.app = app
        self.db = open_database(app.config["DB_FILE"])
        self.manager = Person(app, "Maya", "manager")
        self.member = Person(app, "Arjun", "member")
        self.outsider = Person(app, "Omar", "member")
        self.project = self.manager.call(
            "POST", "/projects", {"key": "web", "name": "Website", "owner_id": self.manager.id}).body
        self.manager.call("PUT", f"/projects/{self.project['id']}/members/{self.member.id}")

    def create_task(self, **fields):
        response = self.manager.call(
            "POST", "/tasks", {"project_id": self.project["id"], "title": "Task", **fields})
        assert response.status == 201, response.text
        return response.body

    def move(self, person, task_id, *path):
        """Walks a task through each status in turn and returns the last response."""
        for to in path:
            response = person.call("POST", f"/tasks/{task_id}/status", {"to": to})
        return response


@pytest.fixture
def world(tmp_path):
    world = World(create_app(str(tmp_path / "test.db")))
    yield world
    world.db.close()


@pytest.fixture
def refused_by_database():
    return lambda message: pytest.raises(sqlite3.IntegrityError, match=message)
