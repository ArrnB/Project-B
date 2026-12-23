# Decisions

## Before the first decision: Python instead of Java

- **Chose:** Python with Flask, and SQL written by hand.
- **Rejected:** Java with Spring Boot, which was my first idea. Also Django.
- **Why:** I had pictured Java because the brief is full of strict rules. But most of those rules live in SQL and in a few small
  functions, and Python says them in fewer lines. It is also the language I use most. Django would have given me accounts and an
  admin screen, but it hides the SQL, and here the database constraints are the interesting part.

## Decision 1: SQLite as the database

- **Chose:** SQLite, a database in a single file.
- **Rejected:** Postgres on Supabase, which the brief suggests.
- **Why:** It comes with Python and needs no account, and it still has the foreign keys, checks and triggers I want. The cost is
  real: only one server can use the file, only one change is saved at a time, and free hosts often wipe local files. With many users I
  would choose Postgres.

## Decision 2: Deleting a task hides it

- **Chose:** Setting `deleted_at` and leaving the row and its timeline in place.
- **Rejected:** Really deleting the row.
- **Why:** Two goals pull against each other. Managers can delete tasks, but nobody may delete history, "including by
  managers". Hiding the task satisfies both. The cost is that every query must remember to skip deleted tasks.

## Decision 3: The database protects the history

- **Chose:** Triggers that refuse any update or delete on `task_events`.
- **Rejected:** Simply not building an edit or delete endpoint.
- **Why:** Leaving out the endpoint only works until someone adds one. With triggers, a mistake in the server fails loudly.
  Someone with direct access to the file could still remove the triggers, so this guards against the app, not against a
  database administrator.

## Decision 4: Follow the status rules exactly

- **Chose:** Only the moves the brief names. Reopening goes to In Progress.
- **Rejected:** Adding In Review back to In Progress, which many teams would expect.
- **Why:** The brief says any other jump must be rejected. Adding a move because it seems sensible would break a written rule.
  It is one word in `lifecycle.py` if the client wants it. The brief does not say where reopened work goes. I chose
  In Progress because someone is about to work on it again.

## Decision 5: How a dismissed alert comes back

- **Chose first:** Saving the due date with each dismissal, and hiding the alert while the two dates match.
- **Rejected at first:** Deleting dismissals when the due date changes.
- **Why:** It looked neat. Nothing had to run when a date changed, because a new date would no longer match.
- **Later reversed:** My test moved a date into the future and then back to the original day. The dates matched again, so the
  alert stayed hidden, although the brief says it returns when the due date changes. Now a trigger deletes the dismissals on
  every due date change. It is a trigger so that no future way of changing a date can forget it.

## Decision 6: Bulk changes save each task separately

- **Chose:** Each task succeeds or fails alone, and rejected tasks are tried again while others are still succeeding.
- **Rejected:** One transaction for the whole batch. Also a single pass in the order selected.
- **Why:** The brief asks for a result per task, so all-or-nothing is out. A single pass has a subtle flaw: select a task and
  its blocker, move both to Done, and the result depends on which was ticked first. Trying again removes that.

## Decision 7: "Today" belongs to the company, not the server

- **Chose:** One time zone setting, `Asia/Kolkata` by default, used for overdue tasks and weekly totals.
- **Rejected:** The server's own clock, which is usually UTC on a host.
- **Why:** In India, UTC is still on yesterday's date until 5:30 in the morning, so overdue tasks would appear late. A task
  due today is not overdue until tomorrow. A company with offices in several time zones would need something better.

## Decision 8: The screens never decide what is legal

- **Chose:** The server works out `allowed_moves` for each task, and the template draws one button per move.
- **Rejected:** Repeating the status rules inside the templates.
- **Why:** Two copies of a rule drift apart. The bulk menu is the exception: it offers all five statuses, because the legal
  ones differ per task, and the report explains each refusal.

## Decision 9: Pages made on the server, with no JavaScript

- **Chose:** Jinja templates with ordinary forms and links.
- **Rejected:** A separate React app that talks to the JSON API.
- **Why:** The whole project stays in one language, with one thing to run and nothing to build. The cost is comfort: every
  action loads a page, filters need an Apply button, and "select all" is a link. The JSON API stays, because the tests use
  it and it proves the rules do not depend on the pages.

## Decision 10: Host on PythonAnywhere, not Render

- **Chose:** One PythonAnywhere web app, keeping the SQLite file on its disk.
- **Rejected:** Render, my first plan. Also moving to hosted Postgres just for the demo.
- **Why:** Render's free disk is wiped on every restart, so reviewers' changes would vanish and the demo would have to be
  seeded on each start. Its free service also sleeps when idle, so the first visit can wait about a minute, which a reviewer
  could read as a broken link. PythonAnywhere keeps the disk and does not sleep, so the hosted copy behaves like a local one,
  and no code changed. The cost is a monthly renewal of the free plan and a small daily CPU limit, both fine for a review.
