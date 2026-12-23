# Architecture

## What are the moving pieces, and how do they talk to each other?

1. **Screens** (`tracker/templates`): Jinja templates that Flask turns into HTML. They hold no rules of their own.
2. **Server** (`tracker/`): a Flask app that checks who you are and applies the rules. It returns pages for people and JSON
   under `/api`.
3. **Database**: one SQLite file, opened directly by the server.

```
Browser  --forms and links, with a session cookie-->  Flask server  --SQL-->  SQLite file
```

Inside the server, each request passes through layers:

| Layer | Folder | Job |
|-------|--------|-----|
| Routes | `tracker/routes` | Read the request, check the role, call one service. |
| Services | `tracker/services` | The rules. Each change and its history entry are saved together or not at all. |
| Schema | `tracker/schema.sql` | The last line of defence: keys, checks and triggers. |

Two small pieces carry the most weight. `visible_projects_sql` is the only definition of what a person may see. `lifecycle.py`
is the only definition of legal status moves.

## Where does each piece run?

Everything runs in one Python process, with the SQLite file on the same machine.

- **On my computer:** `python -m tracker` starts Waitress on port 4000, and Flask serves the pages, the stylesheet and the API.
- **Live, at https://arrnb.pythonanywhere.com:** PythonAnywhere's own web server loads the same Flask app through a short WSGI
  file, serves the stylesheet directly, and forces HTTPS. The database file sits on its disk, which survives restarts.
  `APP_ENV=production` in the server's `.env` makes the sign-in cookie HTTPS-only.

There is no separate frontend to build or host, and one address means the cookie works without any cross-site setup. Each
request opens its own database connection and closes it at the end.

## What is the request path for one representative user action, end to end?

Rohan tries to move a task to Done while the task blocking it is unfinished:
1. The browser submits a form to `POST /tasks/5/status` with `to=done`. The session cookie goes with it.
2. `require_sign_in` calls `current_user`, which hashes the cookie's token,
   finds the session and loads Rohan.
3. The route calls `move_task`, which opens a transaction.
4. `get_task` loads the task only if Rohan can see its project. Otherwise he gets "Task not found".
5. `assert_move_is_legal` finds the unfinished blocker, and the server answers **409** with the task page and the reason on it.
6. If the blocker were finished, the server would update the status, set `completed_at`, add a timeline entry and commit.
7. The server redirects back to the task, and the page draws the new list of legal moves.

A program can do the same with `POST /api/tasks/5/status` and `{ "to": "done" }`. Both routes call the same `move_task`.

The button is normally hidden, so step 1 should not happen. The server check still matters, because someone else may have
reopened the blocker a second earlier, and because anyone can send a request without using the screens.

## What did you decide *not* to build, and why?

- **Live updates.** Other people's changes appear on the next load. The brief never asks for more.
- **Sign-up, password reset and a People screen.** The company will need them eventually, but they are not among the ten
  goals. A command adds people for now.
- **A table or job for alerts.** An alert is just a query: past due and not done. Nothing can fall out of step.
- **A board view, time tracking and saved filters.** These are stretch ideas. Filters do live in the page address, so a
  filtered list can be bookmarked.
