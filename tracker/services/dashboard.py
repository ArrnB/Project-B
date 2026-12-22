from ..dates import add_days, monday_of, start_of_day, today
from ..db import scalar
from .lifecycle import STATUSES
from .projects import visible_projects_sql
from .users import list_users

CHART_WEEKS = 8


def get_dashboard(db, user):
    visible, params = visible_projects_sql(user)
    scope = f"""
        FROM tasks t JOIN projects p ON p.id = t.project_id
        WHERE t.deleted_at IS NULL AND p.archived_at IS NULL AND p.id IN ({visible})"""
    now = today()
    this_week = monday_of(now)
    next_week = add_days(this_week, 7)

    headline = db.execute(f"""
        SELECT count(*) FILTER (WHERE t.status <> 'done') AS open,
               count(*) FILTER (WHERE t.status <> 'done' AND t.due_date < ?) AS overdue,
               count(*) FILTER (WHERE t.status <> 'done' AND t.due_date >= ? AND t.due_date < ?) AS due_this_week,
               count(*) FILTER (WHERE t.completed_at >= ?) AS completed_this_week
        {scope}""", [now, this_week, next_week, start_of_day(this_week), *params]).fetchone()
    counts = {row["status"]: row["count"] for row in db.execute(
        f"SELECT t.status, count(*) AS count {scope} GROUP BY t.status", params)}

    return {
        "headline": headline,
        "by_status": [{"status": status, "count": counts.get(status, 0)} for status in STATUSES],
        "by_assignee": _workload(db, user, scope, params, now),
        "completions": _completions_by_week(db, scope, params, this_week),
    }


def _workload(db, user, scope, params, now):
    rows = db.execute(f"""
        SELECT a.user_id, count(*) AS open, count(DISTINCT t.project_id) AS projects,
               count(*) FILTER (WHERE t.due_date < ?) AS overdue
        FROM (SELECT t.id, t.project_id, t.due_date {scope} AND t.status <> 'done') t
        LEFT JOIN task_assignees a ON a.task_id = t.id
        GROUP BY a.user_id""", [now, *params]).fetchall()
    by_user = {row["user_id"]: row for row in rows}
    nothing = {"open": 0, "projects": 0, "overdue": 0}
    # People with no work are listed too: "who is free" matters as much as "who is overloaded".
    people = [{**nothing, **by_user.get(person["id"], {}), "user_id": person["id"], "name": person["name"]}
              for person in list_users(db, user)]
    if None in by_user:
        people.append({**by_user[None], "name": "Unassigned"})
    return sorted(people, key=lambda person: (-person["open"], person["name"].casefold()))


def _completions_by_week(db, scope, params, this_week):
    weeks = []
    for weeks_ago in reversed(range(CHART_WEEKS)):
        week_start = add_days(this_week, -7 * weeks_ago)
        count = scalar(db, f"SELECT count(*) {scope} AND t.completed_at >= ? AND t.completed_at < ?",
                       [*params, start_of_day(week_start), start_of_day(add_days(week_start, 7))])
        weeks.append({"week_start": week_start, "count": count})
    return weeks
