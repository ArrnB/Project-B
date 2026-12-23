# Submission

## Links

- **GitHub repository:** https://github.com/ArrnB/Project-B
- **Live application:** https://arrnb.pythonanywhere.com (sign in with any demo account below)

## Notes for the reviewer

You need Python 3.11 or newer. From the project folder:

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed
python -m tracker
```

Then open http://localhost:4000. Run the tests with `python -m pytest`. On Windows, activate with
`.venv\Scripts\activate` instead.

- To reset the demo data, stop the server, delete the `data` folder and run `python -m scripts.seed` again.
- To change the port or time zone, copy `.env.example` to `.env`.
- To add a person: `NEW_PASSWORD=... python -m scripts.add_user "Full Name" name@example.com member`.

**Hosting.** The live copy runs on PythonAnywhere's free plan, as one Python web app that serves both the pages and the API.
Its disk is kept between restarts, so the SQLite file and any changes you make stay there (Decision 10). It does not sleep
when idle. The free plan has to be renewed once a month from the Web tab, so if the link is ever down, that is the reason.
The server keeps its own copy of Flask in a `vendor` folder, so commands run there need one extra setting. In a
PythonAnywhere Bash console:

```sh
cd ~/Project-B && export PYTHONPATH=vendor
rm -rf data && python3.11 -m scripts.seed      # reset the demo data, then press Reload on the Web tab
NEW_PASSWORD=... python3.11 -m scripts.add_user "Full Name" name@example.com member      # add a person
```

## Demo credentials

| Role | Email | Password |
|------|-------|----------|
| Manager | meera@demo.test | demo-pass-2026 |
| Manager | daniel@demo.test | demo-pass-2026 |
| Member, on three projects | rohan@demo.test | demo-pass-2026 |
| Member, on no projects | ishaan@demo.test | demo-pass-2026 |

## Stack

| Layer | What you used | Why |
|-------|---------------|-----|
| Frontend | Jinja templates and plain CSS | Flask renders the pages, so there is no JavaScript and nothing to build. |
| Backend | Python with Flask | My strongest language, and Flask is small enough that I can explain every line. My first idea was Java. |
| Database | SQLite | It comes with Python, and it still has real foreign keys, checks and triggers. |
| Hosting | PythonAnywhere, free plan | Its disk survives restarts, so SQLite works as it does locally. See the note above. |

## Goal checklist

| # | Goal | Status | Notes |
|---|------|--------|-------|
| 1 | Accounts and roles | Done | Role checks are on the server. People are added with a command, not a screen. |
| 2 | Projects | Done | Archived projects are read-only until restored. |
| 3 | Tasks inside projects | Done | Deleted tasks are hidden, not erased, so their history survives. |
| 4 | Task lifecycle | Done | Only the moves named in the brief. In Review cannot go back to In Progress. |
| 5 | Assignment | Done | The database also refuses an assignee who is not on the project. |
| 6 | Finding things | Done | Search, filters, sorting and paging all run in SQL. 25 tasks per page. |
| 7 | Bulk changes and CSV | Done | Up to 200 tasks per request. The screen selects one page at a time. |
| 8 | Dashboard | Done | Weeks run Monday to Sunday in the company time zone. |
| 9 | Permanent history | Done | Database triggers refuse any edit or delete of a timeline entry. |
| 10 | Overdue alerts | Done | Dismissing hides an alert only for the person who dismissed it. |

Stretch: circular blockers are refused across chains of any length.

## How much time did you actually spend?

14 hours 15 minutes, over three days. The daily split is in `docs/plan.md`.

## What would you do next, with another 12 hours?

1. Move from SQLite to Postgres, so more than one server can share the data.
2. Limit repeated sign-in attempts. Nothing slows down password guessing today.
3. Add a People screen so managers can add staff and reset passwords.
4. Warn when two people edit the same task. Today the last save wins, although the timeline shows both changes.
5. Write browser tests. My tests check the rules and the HTML the server returns, but no test drives a real browser.

## What are you least happy with in this codebase, and why?

Every action loads a whole new page. It is simple and never shows old data, but dismissing one alert rebuilds the full list, and
choosing a filter needs a press of Apply. The blocker picker also lists every unfinished task in the project. All of this is
fine at this size and clumsy at a larger one.

I am also unsure about not letting a task go from In Review back to In Progress. The brief says any other jump must be
rejected, so I followed it, but real reviewers send work back all the time. I would ask the client.
