"""Fills an empty database with demo data: python -m scripts.seed"""
import os
import sys
from datetime import datetime, timedelta
from unittest.mock import patch

from scripts.seed_data import PEOPLE, PROJECTS
from tracker import config, dates
from tracker.db import open_database, scalar
from tracker.services.projects import add_member, create_project, set_archived
from tracker.services.tasks import add_comment, create_task, move_task, update_task
from tracker.services.users import create_user

PATHS = {
    "backlog": [],
    "in_progress": ["in_progress"],
    "in_review": ["in_progress", "in_review"],
    "blocked": ["in_progress", "blocked"],
    "done": ["in_progress", "in_review", "done"],
}

REAL_NOW = dates.utc_now()
SEED_DAY = dates.today()


def seed(db, clock):
    def set_clock(days_ago, hour):
        moment = datetime.fromisoformat(dates.start_of_day(dates.add_days(SEED_DAY, -days_ago)))
        clock.return_value = min(moment + timedelta(hours=hour), REAL_NOW)

    set_clock(75, 9)
    password = os.environ.get("SEED_PASSWORD", "demo-pass-2026")
    users = {person["name"].split()[0]: {"id": create_user(db, password=password, **person), "role": person["role"]}
             for person in PEOPLE}

    for spec in PROJECTS:
        set_clock(70, 10)
        owner = users[spec["owner"]]
        project = create_project(db, owner, {**spec, "owner_id": owner["id"]})
        for name in spec["team"]:
            add_member(db, owner, project["id"], users[name]["id"])
        task_ids = {}
        for task in spec["tasks"]:
            task_ids[task["title"]] = seed_task(db, set_clock, users, owner, project, task_ids, task)
        if spec.get("archived"):
            set_clock(12, 17)
            set_archived(db, owner, project["id"], True)


def seed_task(db, set_clock, users, owner, project, task_ids, task):
    created = task["created"]
    finished = task.get("finished", created // 3)
    who = task.get("who", [])
    worker = users[who[0]] if who else owner
    due_date = dates.add_days(SEED_DAY, task["due"]) if "due" in task else None
    first_due_date = dates.add_days(SEED_DAY, task["moved_from"]) if "moved_from" in task else due_date

    set_clock(created, 11)
    task_id = create_task(db, owner, {
        "project_id": project["id"],
        "title": task["title"],
        "description": task.get("description"),
        "priority": task.get("priority"),
        "due_date": first_due_date,
        "assignee_ids": [users[name]["id"] for name in who],
        "blocker_ids": [task_ids[task["blocked_by"]]] if "blocked_by" in task else [],
    })["id"]

    path = PATHS[task["status"]]
    for index, to in enumerate(path):
        remaining = len(path) - 1 - index
        set_clock(finished + remaining * min(2, (created - finished) // 3), 12 + index)
        move_task(db, worker, task_id, to)
    if first_due_date != due_date:
        update_task(db, owner, task_id, {"due_date": due_date})
    if "comment" in task:
        add_comment(db, worker, task_id, task["comment"])
    return task_id


database = open_database(config.DB_FILE)
if scalar(database, "SELECT count(*) FROM users"):
    sys.exit("The database already has data, so nothing was seeded. Delete the database file to start again.")

# The clock is moved so that the real services write a history that looks several weeks old.
with patch("tracker.dates.utc_now") as fake_clock:
    seed(database, fake_clock)
print(f"Seeded {len(PEOPLE)} people, {len(PROJECTS)} projects and "
      f"{sum(len(project['tasks']) for project in PROJECTS)} tasks.")
