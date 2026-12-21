from .. import dates
from ..auth import hash_password
from ..errors import bad_request
from ..validate import one_of, text
from .projects import visible_projects_sql


def list_users(db, user):
    """Managers see everyone. Members only see people they share a project with."""
    if user["role"] == "manager":
        return db.execute("SELECT id, name, role FROM users ORDER BY name").fetchall()
    visible, params = visible_projects_sql(user)
    return db.execute(f"""
        SELECT id, name, role FROM users
        WHERE id = ? OR id IN (SELECT user_id FROM project_members WHERE project_id IN ({visible}))
        ORDER BY name""", (user["id"], *params)).fetchall()


def create_user(db, name, email, password, role):
    if len(password or "") < 8:
        raise bad_request("Password must be at least 8 characters.")
    return db.execute("""
        INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)""",
        (text(name, "Name"), text(email, "Email"), hash_password(password),
         one_of(role, ["manager", "member"], "Role"), dates.timestamp())).lastrowid
