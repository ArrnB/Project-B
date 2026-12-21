from .. import dates
from .. import validate as check
from ..db import transaction
from ..errors import bad_request, conflict, not_found
from .timeline import record_event

PROJECT_COLUMNS = """
    p.id, p.key, p.name, p.description, p.owner_id, o.name AS owner_name, p.archived_at, p.created_at"""


def visible_projects_sql(user):
    """Every project-scoped query uses this one rule for "what may this person see"."""
    if user["role"] == "manager":
        return "SELECT id FROM projects", []
    return "SELECT project_id FROM project_members WHERE user_id = ?", [user["id"]]


def list_projects(db, user, archived=False):
    visible, params = visible_projects_sql(user)
    return db.execute(f"""
        SELECT {PROJECT_COLUMNS},
          (SELECT count(*) FROM tasks t WHERE t.project_id = p.id AND t.deleted_at IS NULL) AS task_count,
          (SELECT count(*) FROM tasks t WHERE t.project_id = p.id AND t.deleted_at IS NULL
             AND t.status <> 'done') AS open_count,
          (SELECT count(*) FROM project_members m WHERE m.project_id = p.id) AS member_count
        FROM projects p JOIN users o ON o.id = p.owner_id
        WHERE p.id IN ({visible}) AND p.archived_at IS {"NOT NULL" if archived else "NULL"}
        ORDER BY p.name""", params).fetchall()


def get_project(db, user, project_id):
    visible, params = visible_projects_sql(user)
    project = db.execute(f"""
        SELECT {PROJECT_COLUMNS} FROM projects p JOIN users o ON o.id = p.owner_id
        WHERE p.id = ? AND p.id IN ({visible})""", (project_id, *params)).fetchone()
    if not project:
        raise not_found("Project not found.")
    project["members"] = db.execute("""
        SELECT u.id, u.name, u.email, u.role FROM project_members m JOIN users u ON u.id = m.user_id
        WHERE m.project_id = ? ORDER BY u.name""", (project_id,)).fetchall()
    return project


def get_active_project(db, user, project_id):
    project = get_project(db, user, project_id)
    if project["archived_at"]:
        raise conflict("This project is archived. Restore it to make changes.")
    return project


def create_project(db, user, data):
    fields = _read_fields(db, data)
    with transaction(db):
        _assert_key_is_free(db, fields["key"])
        project_id = db.execute("""
            INSERT INTO projects (key, name, description, owner_id, created_at)
            VALUES (:key, :name, :description, :owner_id, :now)""", {**fields, "now": dates.timestamp()}).lastrowid
        _insert_member(db, project_id, fields["owner_id"])
        return get_project(db, user, project_id)


def update_project(db, user, project_id, data):
    with transaction(db):
        current = get_active_project(db, user, project_id)
        fields = _read_fields(db, {**current, **data})
        _assert_key_is_free(db, fields["key"], except_id=project_id)
        db.execute("""
            UPDATE projects SET key = :key, name = :name, description = :description, owner_id = :owner_id
            WHERE id = :id""", {**fields, "id": project_id})
        _insert_member(db, project_id, fields["owner_id"])
        return get_project(db, user, project_id)


def set_archived(db, user, project_id, archived):
    get_project(db, user, project_id)
    db.execute("UPDATE projects SET archived_at = ? WHERE id = ?",
               (dates.timestamp() if archived else None, project_id))
    return get_project(db, user, project_id)


def add_member(db, user, project_id, user_id):
    with transaction(db):
        get_active_project(db, user, project_id)
        _assert_user_exists(db, user_id)
        _insert_member(db, project_id, user_id)
        return get_project(db, user, project_id)


def remove_member(db, user, project_id, user_id):
    with transaction(db):
        project = get_active_project(db, user, project_id)
        member = next((person for person in project["members"] if person["id"] == user_id), None)
        if not member:
            raise not_found("That person is not on this project.")
        if project["owner_id"] == user_id:
            raise conflict("The project owner cannot be removed. Choose a new owner first.")

        assigned = db.execute("SELECT task_id FROM task_assignees WHERE project_id = ? AND user_id = ?",
                              (project_id, user_id)).fetchall()
        db.execute("DELETE FROM task_assignees WHERE project_id = ? AND user_id = ?", (project_id, user_id))
        for row in assigned:
            record_event(db, row["task_id"], user["id"], "unassigned", old=member["name"])
        db.execute("DELETE FROM project_members WHERE project_id = ? AND user_id = ?", (project_id, user_id))
        return get_project(db, user, project_id)


def _read_fields(db, data):
    owner_id = check.parse_id(data.get("owner_id"), "Owner")
    _assert_user_exists(db, owner_id)
    return {
        "key": check.project_key(data.get("key")),
        "name": check.text(data.get("name"), "Name", max_length=120),
        "description": check.text(data.get("description"), "Description", max_length=5000, required=False),
        "owner_id": owner_id,
    }


def _assert_user_exists(db, user_id):
    if not db.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
        raise bad_request("That person does not exist.")


def _assert_key_is_free(db, key, except_id=0):
    if db.execute("SELECT 1 FROM projects WHERE key = ? AND id <> ?", (key, except_id)).fetchone():
        raise conflict(f"The key {key} is already used by another project.")


def _insert_member(db, project_id, user_id):
    db.execute("INSERT OR IGNORE INTO project_members (project_id, user_id) VALUES (?, ?)", (project_id, user_id))
