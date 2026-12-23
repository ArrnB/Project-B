from .. import dates
from .. import validate as check
from ..db import transaction
from ..errors import bad_request, conflict, not_found
from .lifecycle import STATUS_LABELS, STATUSES, assert_move_is_legal, legal_moves
from .projects import get_active_project, visible_projects_sql
from .timeline import list_events, record_event


def get_task(db, user, task_id):
    visible, params = visible_projects_sql(user)
    task = db.execute(f"""
        SELECT t.id, t.project_id, p.key || '-' || t.number AS ref, p.name AS project_name,
               p.archived_at AS project_archived_at, t.title, t.description, t.priority, t.status,
               t.blocked_from, t.due_date, t.completed_at, t.created_at, t.updated_at
        FROM tasks t JOIN projects p ON p.id = t.project_id
        WHERE t.id = ? AND t.deleted_at IS NULL AND t.project_id IN ({visible})""",
        (task_id, *params)).fetchone()
    if not task:
        raise not_found("Task not found.")

    task["assignees"] = db.execute("""
        SELECT u.id, u.name FROM task_assignees a JOIN users u ON u.id = a.user_id
        WHERE a.task_id = ? ORDER BY u.name""", (task_id,)).fetchall()
    task["blockers"] = db.execute("""
        SELECT t.id, p.key || '-' || t.number AS ref, t.title, t.status
        FROM task_blockers b JOIN tasks t ON t.id = b.blocker_id JOIN projects p ON p.id = t.project_id
        WHERE b.task_id = ? ORDER BY t.number""", (task_id,)).fetchall()
    task["allowed_moves"] = [] if task["project_archived_at"] else legal_moves(task, _unfinished(task["blockers"]))
    return task


def get_task_with_timeline(db, user, task_id):
    return {**get_task(db, user, task_id), "timeline": list_events(db, task_id)}


def list_blocker_choices(db, project_id, task=None):
    """Unfinished tasks in a project the caller may see, plus the given task's current blockers."""
    current = {blocker["id"] for blocker in task["blockers"]} if task else set()
    rows = db.execute("""
        SELECT t.id, p.key || '-' || t.number AS ref, t.title, t.status
        FROM tasks t JOIN projects p ON p.id = t.project_id
        WHERE t.project_id = ? AND t.deleted_at IS NULL ORDER BY t.number""", (project_id,)).fetchall()
    return [row for row in rows
            if row["id"] in current or (row["status"] != "done" and (task is None or row["id"] != task["id"]))]


def create_task(db, user, data):
    project_id = check.parse_id(data.get("project_id"), "Project")
    fields = {
        "title": check.text(data.get("title"), "Title"),
        "description": check.text(data.get("description"), "Description", max_length=10_000, required=False),
        "priority": check.one_of(data.get("priority") or "medium", check.PRIORITIES, "Priority"),
        "due_date": check.optional_date(data.get("due_date"), "Due date"),
    }
    with transaction(db):
        get_active_project(db, user, project_id)
        task_id = db.execute("""
            INSERT INTO tasks (project_id, number, title, description, priority, due_date, created_at, updated_at)
            SELECT :project_id, coalesce(max(number), 0) + 1, :title, :description, :priority, :due_date, :now, :now
            FROM tasks WHERE project_id = :project_id""",
            {**fields, "project_id": project_id, "now": dates.timestamp()}).lastrowid
        record_event(db, task_id, user["id"], "created", new=fields["title"])
        task = get_task(db, user, task_id)
        if data.get("assignee_ids"):
            _set_assignees(db, user, task, data["assignee_ids"])
        if data.get("blocker_ids"):
            _set_blockers(db, user, task, data["blocker_ids"])
        return get_task(db, user, task_id)


def update_task(db, user, task_id, data):
    if "status" in data:
        raise bad_request("Use the status endpoint to move a task.")
    with transaction(db):
        task = _get_editable_task(db, user, task_id)
        if "title" in data:
            _change_field(db, user, task, "title", check.text(data["title"], "Title"))
        if "description" in data:
            description = check.text(data["description"], "Description", max_length=10_000, required=False)
            _change_field(db, user, task, "description", description)
        if "priority" in data:
            _change_field(db, user, task, "priority", check.one_of(data["priority"], check.PRIORITIES, "Priority"))
        if "due_date" in data:
            _change_field(db, user, task, "due_date", check.optional_date(data["due_date"], "Due date"))
        if "assignee_ids" in data:
            _set_assignees(db, user, task, data["assignee_ids"])
        if "blocker_ids" in data:
            _set_blockers(db, user, task, data["blocker_ids"])
        return get_task(db, user, task_id)


def move_task(db, user, task_id, to):
    check.one_of(to, STATUSES, "Status")
    with transaction(db):
        task = _get_editable_task(db, user, task_id)
        assert_move_is_legal(task, to, _unfinished(task["blockers"]))
        db.execute("UPDATE tasks SET status = ?, blocked_from = ?, completed_at = ? WHERE id = ?", (
            to,
            task["status"] if to == "blocked" else None,
            dates.timestamp() if to == "done" else None,
            task_id,
        ))
        record_event(db, task_id, user["id"], "field_changed", field="status",
                     old=STATUS_LABELS[task["status"]], new=STATUS_LABELS[to])
        return get_task(db, user, task_id)


def add_assignee(db, user, task_id, user_id):
    with transaction(db):
        task = _get_editable_task(db, user, task_id)
        _set_assignees(db, user, task, [*_ids(task["assignees"]), user_id])


def remove_assignee(db, user, task_id, user_id):
    with transaction(db):
        task = _get_editable_task(db, user, task_id)
        if user_id not in _ids(task["assignees"]):
            raise conflict("That person is not assigned to this task.")
        _set_assignees(db, user, task, [other for other in _ids(task["assignees"]) if other != user_id])


def add_comment(db, user, task_id, body):
    comment = check.text(body, "Comment", max_length=5000)
    with transaction(db):
        _get_editable_task(db, user, task_id)
        record_event(db, task_id, user["id"], "comment", new=comment)
        return get_task_with_timeline(db, user, task_id)


def delete_task(db, user, task_id):
    """Soft delete: the row and its history stay, so the timeline promise holds even here."""
    with transaction(db):
        task = _get_editable_task(db, user, task_id)
        dependents = db.execute("SELECT task_id FROM task_blockers WHERE blocker_id = ?", (task_id,)).fetchall()
        db.execute("DELETE FROM task_blockers WHERE task_id = ? OR blocker_id = ?", (task_id, task_id))
        for row in dependents:
            record_event(db, row["task_id"], user["id"], "blocker_removed", old=_describe(task))
        record_event(db, task_id, user["id"], "deleted", old=task["title"])
        db.execute("UPDATE tasks SET deleted_at = ? WHERE id = ?", (dates.timestamp(), task_id))


def _get_editable_task(db, user, task_id):
    task = get_task(db, user, task_id)
    if task["project_archived_at"]:
        raise conflict("This project is archived. Restore it to make changes.")
    return task


def _change_field(db, user, task, column, value):
    # column is always one of the fixed names in update_task, never text from a request.
    if task[column] == value:
        return
    db.execute(f"UPDATE tasks SET {column} = ? WHERE id = ?", (value, task["id"]))
    record_event(db, task["id"], user["id"], "field_changed", field=column, old=task[column], new=value)


def _set_assignees(db, user, task, user_ids):
    wanted = check.id_list(user_ids, "Assignees")
    current = {person["id"]: person["name"] for person in task["assignees"]}
    members = {person["id"]: person["name"] for person in db.execute("""
        SELECT u.id, u.name FROM project_members m JOIN users u ON u.id = m.user_id
        WHERE m.project_id = ?""", (task["project_id"],))}

    for user_id in wanted:
        if user_id in current:
            continue
        if user_id not in members:
            raise conflict("Only members of the project can be assigned to its tasks.")
        db.execute("INSERT INTO task_assignees (project_id, task_id, user_id) VALUES (?, ?, ?)",
                   (task["project_id"], task["id"], user_id))
        record_event(db, task["id"], user["id"], "assigned", new=members[user_id])
    for user_id, name in current.items():
        if user_id in wanted:
            continue
        db.execute("DELETE FROM task_assignees WHERE task_id = ? AND user_id = ?", (task["id"], user_id))
        record_event(db, task["id"], user["id"], "unassigned", old=name)


def _set_blockers(db, user, task, blocker_ids):
    wanted = check.id_list(blocker_ids, "Blocking tasks")
    current = {blocker["id"]: blocker for blocker in task["blockers"]}

    for blocker_id, blocker in current.items():
        if blocker_id in wanted:
            continue
        db.execute("DELETE FROM task_blockers WHERE task_id = ? AND blocker_id = ?", (task["id"], blocker_id))
        record_event(db, task["id"], user["id"], "blocker_removed", old=_describe(blocker))
    for blocker_id in wanted:
        if blocker_id in current:
            continue
        if blocker_id == task["id"]:
            raise conflict("A task cannot block itself.")
        blocker = get_task(db, user, blocker_id)
        if blocker["project_id"] != task["project_id"]:
            raise conflict("A blocking task must be in the same project.")
        if task["status"] == "done" and blocker["status"] != "done":
            raise conflict(f"This task is already Done. Reopen it before adding {blocker['ref']} as a blocker.")
        if _depends_on(db, blocker_id, task["id"]):
            raise conflict(f"{blocker['ref']} already waits on {task['ref']}, so neither could ever finish.")
        db.execute("INSERT INTO task_blockers (project_id, task_id, blocker_id) VALUES (?, ?, ?)",
                   (task["project_id"], task["id"], blocker_id))
        record_event(db, task["id"], user["id"], "blocker_added", new=_describe(blocker))


def _depends_on(db, task_id, target_id):
    return db.execute("""
        WITH RECURSIVE upstream(id) AS (
          SELECT blocker_id FROM task_blockers WHERE task_id = ?
          UNION
          SELECT b.blocker_id FROM task_blockers b JOIN upstream u ON b.task_id = u.id
        )
        SELECT 1 FROM upstream WHERE id = ?""", (task_id, target_id)).fetchone() is not None


def _unfinished(blockers):
    return [blocker for blocker in blockers if blocker["status"] != "done"]


def _ids(people):
    return [person["id"] for person in people]


def _describe(task):
    return f"{task['ref']} {task['title']}"
