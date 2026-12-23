from .. import dates
from ..db import scalar
from ..errors import conflict
from .projects import visible_projects_sql
from .tasks import get_task


def _open_alerts_sql(user):
    visible, params = visible_projects_sql(user)
    sql = f"""
        FROM tasks t JOIN projects p ON p.id = t.project_id
        WHERE t.due_date < ? AND t.status <> 'done' AND t.deleted_at IS NULL AND p.archived_at IS NULL
          AND p.id IN ({visible})
          AND NOT EXISTS (SELECT 1 FROM alert_dismissals d WHERE d.task_id = t.id AND d.user_id = ?)"""
    return sql, [dates.today(), *params, user["id"]]


def list_alerts(db, user):
    sql, params = _open_alerts_sql(user)
    rows = db.execute(f"""
        SELECT t.id, p.key || '-' || t.number AS ref, t.title, p.name AS project_name, t.priority, t.status,
               t.due_date, CAST(julianday(?) - julianday(t.due_date) AS INTEGER) AS days_late,
               EXISTS (SELECT 1 FROM task_assignees a WHERE a.task_id = t.id AND a.user_id = ?) AS can_dismiss
        {sql} ORDER BY t.due_date, t.id""", [dates.today(), user["id"], *params]).fetchall()
    return [{**row, "can_dismiss": bool(row["can_dismiss"])} for row in rows]


def count_alerts(db, user):
    sql, params = _open_alerts_sql(user)
    return scalar(db, f"SELECT count(*) {sql}", params)


def dismiss_alert(db, user, task_id):
    task = get_task(db, user, task_id)
    if all(person["id"] != user["id"] for person in task["assignees"]):
        raise conflict("You can only dismiss alerts for tasks assigned to you.")
    if not task["due_date"] or task["due_date"] >= dates.today() or task["status"] == "done":
        raise conflict("This task is not overdue.")
    db.execute("INSERT OR IGNORE INTO alert_dismissals (task_id, user_id) VALUES (?, ?)", (task_id, user["id"]))
