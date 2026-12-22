# Architecture

Draft. The screens arrive on day 3, so this covers the server for now.

## What are the moving pieces, and how do they talk to each other?

- **Server** (`tracker/`): a Flask app that checks who you are, applies the rules and returns JSON.
- **Database**: one SQLite file, opened directly by the server.
- **Screens**: planned, as Jinja templates in `tracker/templates`.

Inside the server, each request passes through layers:

| Layer | Folder | Job |
|-------|--------|-----|
| Routes | `tracker/routes` | Read the request, check the role, call one service. |
| Services | `tracker/services` | The rules. Each change and its history entry are saved together or not at all. |
| Schema | `tracker/schema.sql` | The last line of defence: keys, checks and triggers. |

Two small pieces carry the most weight. `visible_projects_sql` is the only definition of what a person may see. `lifecycle.py`
is the only definition of legal status moves.

## Where does each piece run?

One Python process on my machine, on port 4000. Waitress serves the Flask app.

## What is the request path for one representative user action, end to end?

Rohan tries to move a task to Done while the task blocking it is unfinished:
1. The client sends `POST /api/tasks/5/status` with `{ "to": "done" }` and the session cookie.
2. `require_user` hashes the cookie's token, finds the session and loads Rohan.
3. The route calls `move_task`, which opens a transaction.
4. `get_task` loads the task only if Rohan can see its project. Otherwise he gets "Task not found".
5. `assert_move_is_legal` finds the unfinished blocker, and the server answers **409** with the reason.
6. If the blocker were finished, the server would update the status, set `completed_at`, add a timeline entry and commit.

## What did you decide *not* to build, and why?

- **Sign-up and password reset.** They are not among the ten goals. A command adds people for now.
- **A table or job for alerts.** An alert is just a query: past due and not done. Nothing can fall out of step.
