# Submission

Work in progress, end of day 2 of 4. I update this file every evening.

## Links

- **GitHub repository:** to be added
- **Live application:** to be added

## Notes for the reviewer

There are no screens yet, only the server. You need Python 3.11 or newer.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
NEW_PASSWORD=practice-pass python -m scripts.add_user "Meera Nair" meera@demo.test manager
python -m tracker
```

The API is then at http://localhost:4000/api.

## Stack

| Layer | What you used | Why |
|-------|---------------|-----|
| Frontend | Planned: Jinja templates | Flask renders them, so the screens stay in the same Python project. |
| Backend | Python with Flask | My strongest language, and Flask is small enough that I can explain every line. My first idea was Java. |
| Database | SQLite | It comes with Python, and it still has real foreign keys, checks and triggers. |
| Hosting | Not decided | Day 4 |

## Goal checklist

| # | Goal | Status | Notes |
|---|------|--------|-------|
| 1 | Accounts and roles | Server done | Role checks are on the server. People are added with a command, not a screen. |
| 2 | Projects | Server done | Archived projects are read-only until restored. |
| 3 | Tasks inside projects | Server done | Deleted tasks are hidden, not erased, so their history survives. |
| 4 | Task lifecycle | Server done | Only the moves named in the brief. In Review cannot go back to In Progress. |
| 5 | Assignment | Server done | The database also refuses an assignee who is not on the project. |
| 6 | Finding things | Server done | Search, filters, sorting and paging all run in SQL. |
| 7 | Bulk changes and CSV | Server done | Up to 200 tasks per request. |
| 8 | Dashboard | Server done | Weeks run Monday to Sunday in the company time zone. |
| 9 | Permanent history | Server done | Database triggers refuse any edit or delete of a timeline entry. |
| 10 | Overdue alerts | Server done | Dismissing hides an alert only for the person who dismissed it. |
