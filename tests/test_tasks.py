def test_a_task_walks_the_lifecycle_and_only_offers_legal_moves(world):
    task = world.create_task()
    assert task["allowed_moves"] == ["in_progress"]

    jump = world.move(world.member, task["id"], "done")
    assert jump.status == 409
    assert "Backlog to Done" in jump.body["error"]

    assert world.move(world.member, task["id"], "in_progress").body["allowed_moves"] == ["in_review", "blocked"]
    assert world.move(world.member, task["id"], "in_review").body["allowed_moves"] == ["done", "blocked"]
    assert world.move(world.member, task["id"], "done").body["completed_at"]
    assert world.move(world.member, task["id"], "in_progress").body["completed_at"] is None


def test_unblocking_only_returns_to_the_state_the_task_was_blocked_from(world):
    task = world.create_task()
    blocked = world.move(world.member, task["id"], "in_progress", "in_review", "blocked")
    assert blocked.body["allowed_moves"] == ["in_review"]
    assert world.move(world.member, task["id"], "in_progress").status == 409
    assert world.move(world.member, task["id"], "in_review").status == 200


def test_an_unfinished_blocker_stops_a_task_from_being_done(world):
    blocker = world.create_task(title="Blocker")
    task = world.create_task(blocker_ids=[blocker["id"]])
    reviewed = world.move(world.member, task["id"], "in_progress", "in_review")
    assert reviewed.body["allowed_moves"] == ["blocked"]
    refused = world.move(world.member, task["id"], "done")
    assert refused.status == 409
    assert "WEB-1" in refused.body["error"]
    world.move(world.manager, blocker["id"], "in_progress", "in_review", "done")
    assert world.move(world.member, task["id"], "done").status == 200


def test_circular_cross_project_and_self_blockers_are_refused(world):
    a = world.create_task()
    b = world.create_task(blocker_ids=[a["id"]])
    c = world.create_task(blocker_ids=[b["id"]])
    other = world.manager.call("POST", "/projects", {"key": "APP", "name": "App", "owner_id": world.manager.id}).body
    foreign = world.create_task(project_id=other["id"])
    for blocker in (a, c, foreign):
        response = world.manager.call("PATCH", f"/tasks/{a['id']}", {"blocker_ids": [blocker["id"]]})
        assert response.status == 409


def test_only_project_members_can_be_assigned_and_leaving_the_project_unassigns_them(world):
    task = world.create_task(assignee_ids=[world.member.id])
    path = f"/tasks/{task['id']}"
    assert world.manager.call("PATCH", path, {"assignee_ids": [world.outsider.id]}).status == 409
    world.manager.call("DELETE", f"/projects/{world.project['id']}/members/{world.member.id}")
    after = world.manager.get(path)
    assert after["assignees"] == []
    assert after["timeline"][-1]["type"] == "unassigned"
    assert world.member.call("GET", path).status == 404


def test_the_database_itself_refuses_an_assignee_who_is_not_on_the_project(world, refused_by_database):
    task = world.create_task()
    with refused_by_database("FOREIGN KEY"):
        world.db.execute("INSERT INTO task_assignees (project_id, task_id, user_id) VALUES (?, ?, ?)",
                         (world.project["id"], task["id"], world.outsider.id))


def test_members_cannot_delete_tasks_but_managers_can_and_the_history_survives(world):
    task = world.create_task()
    path = f"/tasks/{task['id']}"
    assert world.member.call("DELETE", path).status == 403
    assert world.manager.call("DELETE", path).status == 204
    assert world.manager.call("GET", path).status == 404
    events = world.db.execute("SELECT type FROM task_events WHERE task_id = ?", (task["id"],)).fetchall()
    assert [event["type"] for event in events] == ["created", "deleted"]


def test_the_timeline_records_old_and_new_values_and_cannot_be_rewritten(world, refused_by_database):
    task = world.create_task(title="Old title")
    path = f"/tasks/{task['id']}"
    world.member.call("PATCH", path, {"title": "New title", "priority": "medium"})
    world.member.call("POST", f"{path}/comments", {"body": "Looks good"})
    timeline = world.member.get(path)["timeline"]
    assert [event["type"] for event in timeline] == ["created", "field_changed", "comment"]
    change = timeline[1]
    assert (change["old_value"], change["new_value"], change["actor"]) == ("Old title", "New title", "Arjun")
    with refused_by_database("cannot be changed"):
        world.db.execute("UPDATE task_events SET new_value = 'x'")
    with refused_by_database("cannot be deleted"):
        world.db.execute("DELETE FROM task_events")


def test_a_refused_edit_changes_nothing(world):
    task = world.create_task(title="Before")
    path = f"/tasks/{task['id']}"
    response = world.member.call("PATCH", path, {"title": "After", "assignee_ids": [world.outsider.id]})
    assert response.status == 409
    after = world.member.get(path)
    assert after["title"] == "Before"
    assert len(after["timeline"]) == 1


def test_tasks_in_an_archived_project_are_read_only(world):
    task = world.create_task()
    world.manager.call("POST", f"/projects/{world.project['id']}/archive")
    assert world.manager.get(f"/tasks/{task['id']}")["allowed_moves"] == []
    assert world.move(world.manager, task["id"], "in_progress").status == 409
