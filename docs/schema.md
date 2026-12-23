# Schema

The source of truth is `tracker/schema.sql`. Ids are integers. SQLite has no date type, so times are text in UTC
(`2026-12-21T11:40:00.000Z`) and due dates are plain days (`2026-12-24`).

## Table by table: what columns and types does each one have?

**users**: people who can sign in

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER | Primary key |
| name | TEXT | |
| email | TEXT | Unique, ignoring upper and lower case |
| password_hash | TEXT | Salted scrypt hash, never the password |
| role | TEXT | `manager` or `member` |
| created_at | TEXT | |

**sessions**: who is signed in

| Column | Type | Notes |
|--------|------|-------|
| token_hash | TEXT | Primary key. A leaked database does not contain usable sessions |
| user_id | INTEGER | users |
| expires_at | TEXT | Seven days after sign-in |

**projects**

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER | Primary key |
| key | TEXT | Unique, for example `HRB` |
| name, description | TEXT | |
| owner_id | INTEGER | users |
| archived_at | TEXT | Empty while active |
| created_at | TEXT | |

**project_members**: who is on which project

| Column | Type | Notes |
|--------|------|-------|
| project_id, user_id | INTEGER | Together the primary key |

**tasks**

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER | Primary key |
| project_id | INTEGER | projects |
| number | INTEGER | Unique within the project. Gives `HRB-5` |
| title, description | TEXT | |
| priority | TEXT | `low`, `medium`, `high`, `urgent` |
| status | TEXT | `backlog`, `in_progress`, `in_review`, `blocked`, `done` |
| blocked_from | TEXT | Set only while blocked |
| due_date | TEXT | Optional |
| completed_at | TEXT | Set only while done |
| created_at, updated_at | TEXT | |
| deleted_at | TEXT | Set when a manager deletes the task |

**task_blockers**: which task waits on which

| Column | Type | Notes |
|--------|------|-------|
| project_id | INTEGER | Shared by both tasks, which forces them into the same project |
| task_id, blocker_id | INTEGER | Together the primary key |

**task_assignees**: who is working on what

| Column | Type | Notes |
|--------|------|-------|
| project_id | INTEGER | Used to check project membership |
| task_id, user_id | INTEGER | Together the primary key |

**task_events**: the timeline, comments included

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER | Primary key, also the order of events |
| task_id, actor_id | INTEGER | tasks, users |
| type | TEXT | `created`, `field_changed`, `assigned`, `unassigned`, `blocker_added`, `blocker_removed`, `comment`, `deleted` |
| field | TEXT | Which field changed |
| old_value, new_value | TEXT | A comment's text is in `new_value` |
| created_at | TEXT | |

**alert_dismissals**: who has dismissed which alert

| Column | Type | Notes |
|--------|------|-------|
| task_id, user_id | INTEGER | Together the primary key |

## Which relationships are one-to-many, and which are many-to-many?

**One-to-many:** user to owned projects, user to sessions, project to tasks, task to timeline entries.

**Many-to-many:** people and projects (`project_members`), people and tasks (`task_assignees`), tasks and the tasks that block
them (`task_blockers`), people and dismissed alerts (`alert_dismissals`).

## Which constraints are enforced by the database, and which by application code, and why did you draw the line there?

My rule: if breaking it would leave bad data behind, the database refuses it. If it needs a helpful message or depends on who
is asking, the server handles it. Some rules are in both places, so people get a clear message and the data stays safe if the
server has a bug.

| Rule | Database | Server |
|------|:--------:|:------:|
| Unique emails, project keys and task numbers | Yes | Message for project keys |
| Assignees must be on the project | Yes | Yes |
| Blockers must be in the same project, and never the task itself | Yes | Yes |
| History cannot be edited or deleted | Yes | No code tries to |
| A blocked task remembers where it came from | Yes | Yes |
| Changing a due date brings alerts back | Yes | |
| Legal status moves, unfinished blockers | | Yes |
| Circular blockers | | Yes |
| Roles and what each person can see | | Yes |
| Archived projects are read-only | | Yes |

## What did you deliberately denormalise?

- **`tasks.completed_at`** could be worked out from the timeline. Storing it keeps the dashboard's weekly counts simple.
- **`tasks.updated_at`** is the time of the latest timeline entry. The list sorts by it.
- **`project_id` in `task_blockers` and `task_assignees`** repeats what the task already knows. It lets the database check the
  same-project and membership rules.
- **Names in the timeline** are saved as text. If someone is renamed, old entries keep the name used at the time. That is
  what I want from a history.

## What would break first if this had 100x the data?

My guess on day 1 was text search. I measured it with `python -m scripts.measure`, which fills 12 projects with **120,000
tasks**, and I was wrong. The middle of three runs on my machine:

| Action | Time |
|--------|------|
| Dashboard | 949 ms |
| Text search | 310 ms |
| First page of all tasks | 182 ms |
| Alerts | 110 ms |

The **dashboard** breaks first, and every manager opens it first. Waitress uses four threads, so four slow dashboards at
once would leave everyone else waiting. In order, I would:

1. Combine the eight weekly queries into one, and cache the dashboard for a minute.
2. Page the alerts. The alerts page would list all 15,000 of them, and the menu badge counts them on every page.
3. Add a full-text index, so search no longer reads every description.
4. Move to Postgres, so several servers can share the work and writes no longer queue behind each other.
