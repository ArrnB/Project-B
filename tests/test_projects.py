import pytest


def test_signed_out_requests_and_wrong_passwords_are_refused(world):
    stranger = world.app.test_client()
    assert stranger.get("/api/projects").status_code == 401
    wrong = stranger.post("/api/session", json={"email": "maya@test.dev", "password": "wrong"})
    assert wrong.status_code == 401


def test_signing_out_ends_the_session_on_the_server(world):
    cookie = world.member.browser.get_cookie("tracker_session").value
    assert world.member.call("DELETE", "/session").status == 204
    thief = world.app.test_client()
    thief.set_cookie("tracker_session", cookie)
    assert thief.get("/api/session").status_code == 401


def test_members_cannot_create_edit_archive_or_staff_a_project(world):
    project = f"/projects/{world.project['id']}"
    attempts = [
        ("POST", "/projects", {"key": "NEW", "name": "New", "owner_id": world.member.id}),
        ("PATCH", project, {"name": "Hijacked"}),
        ("POST", f"{project}/archive", None),
        ("PUT", f"{project}/members/{world.outsider.id}", None),
        ("DELETE", f"{project}/members/{world.manager.id}", None),
    ]
    for attempt in attempts:
        assert world.member.call(*attempt).status == 403


def test_members_only_see_projects_they_belong_to(world):
    assert len(world.member.get("/projects")) == 1
    assert len(world.outsider.get("/projects")) == 0
    assert world.outsider.call("GET", f"/projects/{world.project['id']}").status == 404


def test_archiving_hides_a_project_and_restoring_brings_it_back(world):
    manager, project = world.manager, f"/projects/{world.project['id']}"
    manager.call("POST", f"{project}/archive")
    assert len(manager.get("/projects")) == 0
    assert len(manager.get("/projects?archived=true")) == 1
    manager.call("POST", f"{project}/restore")
    assert len(manager.get("/projects")) == 1


def test_duplicate_keys_and_removing_the_owner_are_refused_with_a_reason(world):
    duplicate = world.manager.call("POST", "/projects", {"key": "WEB", "name": "Other", "owner_id": world.manager.id})
    assert duplicate.status == 409
    removal = world.manager.call("DELETE", f"/projects/{world.project['id']}/members/{world.manager.id}")
    assert "owner" in removal.body["error"]


@pytest.mark.parametrize("body", ["{broken", "[1, 2]", '{"key": 5, "name": "X", "owner_id": true}'])
def test_malformed_bodies_get_a_readable_400(world, body):
    response = world.manager.browser.post("/api/projects", data=body, content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["error"]
