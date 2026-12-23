from tracker.dates import add_days, today


def open_page(person, path, status=200):
    response = person.browser.get(path)
    assert response.status_code == status, response.text
    return response.text


def submit(person, path, **form):
    """Posts a form and follows the redirect, as a browser would."""
    return person.browser.post(path, data=form, follow_redirects=True)


def test_signed_out_visitors_are_sent_to_the_sign_in_page(world):
    visitor = world.app.test_client()
    assert visitor.get("/tasks").headers["Location"] == "/sign-in"
    wrong = visitor.post("/sign-in", data={"email": "maya@test.dev", "password": "wrong"})
    assert (wrong.status_code, "incorrect" in wrong.text) == (401, True)
    right = visitor.post("/sign-in", data={"email": "maya@test.dev", "password": "test-password"}, follow_redirects=True)
    assert "<h1>Dashboard</h1>" in right.text
    visitor.post("/sign-out")
    assert visitor.get("/").headers["Location"] == "/sign-in"


def test_every_page_opens_and_manager_controls_are_hidden_from_members(world):
    task = world.create_task(due_date=add_days(today(), -1), assignee_ids=[world.member.id])
    project = f"/projects/{world.project['id']}"
    for path in ("/", "/projects", project, "/tasks", "/my-tasks", f"/tasks/{task['id']}", "/alerts"):
        open_page(world.manager, path)
        open_page(world.member, path)
    assert "Archive</button>" in open_page(world.manager, project)
    assert "Archive</button>" not in open_page(world.member, project)
    for path in ("/projects/new", f"{project}/edit", f"{project}/team"):
        open_page(world.manager, path)
        open_page(world.member, path, status=403)
    open_page(world.outsider, project, status=404)


def test_a_task_page_offers_only_legal_moves(world):
    task = world.create_task()
    page = open_page(world.member, f"/tasks/{task['id']}")
    assert "Move to In Progress" in page
    assert "Move to Done" not in page
    refused = submit(world.member, f"/tasks/{task['id']}/status", to="done")
    assert refused.status_code == 409
    assert "cannot move from Backlog to Done" in refused.text


def test_a_task_can_be_created_and_edited_without_false_history(world):
    new = f"/projects/{world.project['id']}/tasks/new"
    refused = submit(world.member, new, title="Kept text", due_date="nonsense", priority="low")
    assert refused.status_code == 400
    assert "Kept text" in refused.text

    fields = {"title": "Two lines", "description": "one\r\ntwo", "priority": "low", "assignee_ids": [world.member.id]}
    assert submit(world.member, new, **fields).status_code == 200
    task = world.member.get("/tasks")["items"][0]
    before = len(world.member.get(f"/tasks/{task['id']}")["timeline"])
    submit(world.member, f"/tasks/{task['id']}/edit", **fields)
    assert len(world.member.get(f"/tasks/{task['id']}")["timeline"]) == before


def test_a_bulk_change_keeps_the_filters_and_explains_refusals(world):
    ready, started = world.create_task(priority="high"), world.create_task(priority="high")
    world.create_task(title="Filtered out", priority="low")
    world.move(world.member, started["id"], "in_progress")
    page = submit(world.member, "/tasks?priority=high", change="status", to="in_progress",
                  task_ids=[ready["id"], started["id"]]).text
    assert "1 changed, 1 rejected" in page
    assert "already In Progress" in page
    assert "Filtered out" not in page
    assert "Choose a due date" in submit(world.member, "/tasks", change="due_date", task_ids=[ready["id"]]).text


def test_the_list_links_keep_filters_and_ignore_unknown_parameters(world):
    for number in range(27):
        world.create_task(title=f"Job {number}", priority="high")
    page = open_page(world.member, "/tasks?q=job&priority=high&_external=1&task_id=5&select=all")
    assert "/tasks?q=job&amp;priority=high&amp;page=2" in page
    assert page.count(" checked>") == 25


def test_text_from_people_is_escaped(world):
    task = world.create_task(title="<script>alert(1)</script>")
    submit(world.member, f"/tasks/{task['id']}/comments", body="<img src=x>")
    for path in ("/tasks", f"/tasks/{task['id']}"):
        page = open_page(world.member, path)
        assert "<script>" not in page
        assert "<img" not in page


def test_dismissing_an_alert_lowers_the_count_in_the_menu(world):
    task = world.create_task(due_date=add_days(today(), -1), assignee_ids=[world.member.id])
    assert 'aria-label="1 overdue"' in open_page(world.member, "/")
    submit(world.member, f"/alerts/{task['id']}/dismiss")
    assert 'aria-label="1 overdue"' not in open_page(world.member, "/")


def test_a_manager_can_run_a_project_from_the_pages(world):
    created = submit(world.manager, "/projects/new", key="app", name="App", description="", owner_id=world.manager.id)
    assert "<h1>App</h1>" in created.text
    project = next(p for p in world.manager.get("/projects") if p["key"] == "APP")
    path = f"/projects/{project['id']}"
    submit(world.manager, f"{path}/team/{world.outsider.id}", change="add")
    assert "App" in open_page(world.outsider, "/projects")
    submit(world.manager, f"{path}/team/{world.outsider.id}", change="remove")
    open_page(world.outsider, path, status=404)
    submit(world.manager, f"{path}/archive", archived="true")
    assert "App" not in open_page(world.manager, "/projects")
    task = world.create_task()
    assert submit(world.member, f"/tasks/{task['id']}/delete").status_code == 403
    assert submit(world.manager, f"/tasks/{task['id']}/delete").status_code == 200
    open_page(world.manager, f"/tasks/{task['id']}", status=404)


def test_saving_a_form_does_not_record_an_edit_to_text_that_came_from_the_api(world):
    task = world.create_task(title="Two lines", description="one\ntwo")
    before = len(world.member.get(f"/tasks/{task['id']}")["timeline"])
    submit(world.member, f"/tasks/{task['id']}/edit", title="Two lines", description="one\r\ntwo", priority="medium")
    assert len(world.member.get(f"/tasks/{task['id']}")["timeline"]) == before
