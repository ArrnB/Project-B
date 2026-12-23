"""Times the slowest reads with 120,000 tasks in memory: python -m scripts.measure"""
from datetime import timedelta
from time import perf_counter

from tracker import dates
from tracker.db import open_database, transaction
from tracker.services.alerts import list_alerts
from tracker.services.dashboard import get_dashboard
from tracker.services.task_list import list_tasks
from tracker.services.users import create_user

TASKS = 120_000
PROJECTS = 12
CREATED = dates.to_timestamp(dates.utc_now() - timedelta(days=30))

db = open_database(":memory:")
user = {"id": create_user(db, "Measure", "measure@test.dev", "measure-only", "manager"), "role": "manager"}


def task_row(n):
    done = n % 4 != 0
    return (n % PROJECTS + 1, n, f"Task about topic {n}", "Some description text. " * 10,
            "done" if done else "backlog", CREATED if done else None,
            "2020-01-01" if n % 8 == 0 else "2099-01-01", CREATED, CREATED)


with transaction(db):
    db.executemany("INSERT INTO projects (id, key, name, owner_id, created_at) VALUES (?, ?, ?, ?, ?)",
                   ((n, f"P{n}", f"Project {n}", user["id"], CREATED) for n in range(1, PROJECTS + 1)))
    db.executemany("""
        INSERT INTO tasks (project_id, number, title, description, status, completed_at, due_date, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", (task_row(n) for n in range(TASKS)))


def measure(label, run):
    start = perf_counter()
    run()
    print(f"{label:<24}{(perf_counter() - start) * 1000:.0f} ms")


measure("Dashboard", lambda: get_dashboard(db, user))
measure("Text search", lambda: list_tasks(db, user, {"q": "topic 777"}))
measure("First page of all tasks", lambda: list_tasks(db, user, {}))
measure("Alerts", lambda: list_alerts(db, user))
