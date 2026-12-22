import csv
import io
import json

from .. import dates
from .. import validate as check
from ..db import scalar
from .lifecycle import STATUS_LABELS, STATUSES
from .projects import visible_projects_sql

PAGE_SIZE = 25
SORTS = {
    "due": "t.due_date IS NULL, t.due_date",
    "priority": "CASE t.priority WHEN 'low' THEN 1 WHEN 'medium' THEN 2 WHEN 'high' THEN 3 ELSE 4 END",
    "updated": "t.updated_at",
}
CSV_HEADER = ["Task", "Project", "Title", "Status", "Priority", "Assignees", "Due date", "Overdue", "Last updated"]


def list_tasks(db, user, query):
    where, params = _build_filter(user, query)
    requested = check.parse_id(query["page"], "Page") if query.get("page") else 1
    total = scalar(db, f"SELECT count(*) FROM tasks t JOIN projects p ON p.id = t.project_id {where}", params)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(requested, pages)
    items = _select_tasks(db, where, params, query, "LIMIT ? OFFSET ?", [PAGE_SIZE, (page - 1) * PAGE_SIZE])
    return {"items": items, "total": total, "page": page, "pages": pages, "page_size": PAGE_SIZE}


def export_csv(db, user, query):
    where, params = _build_filter(user, query)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(CSV_HEADER)
    for task in _select_tasks(db, where, params, query):
        writer.writerow(_csv_cell(value) for value in (
            task["ref"], task["project_name"], task["title"], STATUS_LABELS[task["status"]], task["priority"],
            "; ".join(person["name"] for person in task["assignees"]), task["due_date"],
            "yes" if task["overdue"] else "no", task["updated_at"],
        ))
    return output.getvalue()


def _build_filter(user, query):
    visible, visible_params = visible_projects_sql(user)
    clauses = ["t.deleted_at IS NULL", f"p.id IN ({visible})"]
    params = [*visible_params]

    def add(sql, *values):
        clauses.append(sql)
        params.extend(values)

    # Archived projects stay out of the way unless someone opens one on purpose.
    if query.get("project"):
        add("p.id = ?", check.parse_id(query["project"], "Project"))
    else:
        add("p.archived_at IS NULL")

    if query.get("q"):
        search = check.text(query["q"], "Search", required=False)
        for wildcard in "\\%_":
            search = search.replace(wildcard, f"\\{wildcard}")
        add(r"(t.title LIKE ? ESCAPE '\' OR t.description LIKE ? ESCAPE '\')", f"%{search}%", f"%{search}%")
    if query.get("status"):
        add("t.status = ?", check.one_of(query["status"], STATUSES, "Status"))
    if query.get("priority"):
        add("t.priority = ?", check.one_of(query["priority"], check.PRIORITIES, "Priority"))
    if query.get("assignee") == "none":
        add("NOT EXISTS (SELECT 1 FROM task_assignees a WHERE a.task_id = t.id)")
    elif query.get("assignee"):
        add("EXISTS (SELECT 1 FROM task_assignees a WHERE a.task_id = t.id AND a.user_id = ?)",
            check.parse_id(query["assignee"], "Assignee"))
    if query.get("overdue") == "true":
        add("t.due_date < ? AND t.status <> 'done'", dates.today())
    return f"WHERE {' AND '.join(clauses)}", params


def _select_tasks(db, where, params, query, paging="", paging_params=()):
    rows = db.execute(f"""
        SELECT t.id, p.key || '-' || t.number AS ref, p.id AS project_id, p.name AS project_name, t.title,
               t.status, t.priority, t.due_date, t.updated_at,
               (t.due_date < ? AND t.status <> 'done') AS overdue,
               (SELECT json_group_array(json_object('id', u.id, 'name', u.name))
                FROM task_assignees a JOIN users u ON u.id = a.user_id WHERE a.task_id = t.id) AS assignees
        FROM tasks t JOIN projects p ON p.id = t.project_id
        {where} ORDER BY {_order_by(query)} {paging}""", [dates.today(), *params, *paging_params]).fetchall()
    return [{**row, "overdue": bool(row["overdue"]), "assignees": json.loads(row["assignees"])} for row in rows]


def _order_by(query):
    sort = check.one_of(query.get("sort") or "updated", SORTS, "Sort")
    direction = check.one_of(query.get("dir") or ("asc" if sort == "due" else "desc"), ["asc", "desc"], "Direction")
    return f"{SORTS[sort]} {direction}, t.id {direction}"


def _csv_cell(value):
    cell = "" if value is None else str(value)
    # Spreadsheets run cells starting with these characters as formulas.
    return f"'{cell}" if cell.startswith(("=", "+", "-", "@", "\t", "\r")) else cell
