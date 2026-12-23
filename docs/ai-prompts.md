# AI prompts

I use an AI assistant for first drafts and for poking holes in my plans. I read everything and test it locally before I commit it.

# Day 1

## Choosing the language

### Prompt

> I have about 12 hours for this brief [pasted README]. My first idea is Java with Spring Boot, but I use Python more.
> Compare Java with Spring Boot, Django and Flask for this brief only. What would each one cost me in setup, and what would
> each one hide?

### What you got

A fair comparison. The useful point was that most of the work is SQL and small rules, so a big framework saves little here.

### What you corrected

It recommended Django for its ready-made accounts and admin screen. I chose Flask, because I want to write the tables and
triggers myself and be able to explain them. Java went no further than an idea.

## Finding the hard parts of the brief

### Prompt

> Here is a take-home brief [pasted README]. Don't write any code. Which of the ten goals contradict each other or leave
> something open? For each one tell me what the options are, I'll decide.

### What you got

A list of seven points. The useful ones: managers can delete tasks but history can never be deleted, and the brief does not
say which status a reopened task goes to.

### What you corrected

It suggested asking the company about each point. I decided them myself and wrote them down (Decisions 2 and 4).

## Tables

### Prompt

> I am using Python with the built-in sqlite3 module and no ORM. Design SQLite tables for goals 1 to 5 and 9. I want the
> database itself to refuse: an assignee who isn't on the project, a blocker from another project, and any edit to history.
> Show me the SQL and explain how each of those three is enforced.

### What you got

The core of `schema.sql`: keys that include `project_id` for the first two, and triggers for the third.

### What you corrected

I did not trust the triggers until I saw them fail, so I wrote a test that runs an UPDATE and a DELETE on `task_events` and
expects an error for both.

## Status rules

### Prompt

> Write the status rules as one small Python file with no database code in it. Backlog > In Progress > In Review > Done.
> Blocked only from In Progress or In Review, and unblocking goes back to where it came from. Done can be reopened to In
> Progress. Done is refused if a blocking task is unfinished. Everything else is refused with a message a normal person
> understands. Also export a function that lists the legal moves for a task so the UI can use it later.

### What you got

`lifecycle.py`, almost as it is now.

### What you corrected

Nothing in the rules. I added tests for unblocking to the wrong status, because that is the easiest rule to get wrong.

## Tests that took minutes

### Prompt

> My pytest suite is painfully slow, although each test only makes a few small requests. Every test creates its own SQLite file
> with WAL switched on, and I use Python's sqlite3 module. Don't guess. How do I find out what is slow, and what is the smallest
> safe fix?

### What you got

A suggestion to time a single commit with `PRAGMA synchronous` on FULL and then OFF. FULL makes SQLite wait for the disk after
every commit.

### What you corrected

I measured it first: about 236 ms per commit on my hard drive, and almost nothing with it off. OFF can corrupt the file, so
I did not take it. I set NORMAL in `connect()`, which is safe from corruption with WAL. The price is that a power cut could
lose the last few changes.

# Day 2

## Overdue alerts (this one came out wrong)

### Prompt

> Add overdue alerts. An alert is a task past its due date that isn't done. You can dismiss an alert only for a task assigned
> to you, and it only disappears for you. If the due date changes, the alert comes back.

### What you got

A table that saved the due date with each dismissal and hid the alert while the dates matched. It read well and I liked it.

### What you corrected

It was wrong. I wrote a test that moves the date into the future and then back to the original day:

```
FAILED tests/test_alerts.py::test_a_dismissed_alert_returns_after_any_due_date_change_even_back_to_the_original_date
E       assert 0 == 1
```

### Follow-up prompt

> Your version fails when the date goes back to its old value, because the saved date matches again. Drop the saved date.
> Delete the dismissals whenever due_date really changes, and do it in the database so no code path can skip it.

That gave the trigger I use now (Decision 5).

## Search and filters

### Prompt

> Write GET /api/tasks as a Flask route with a plain service function behind it: search in title and description, filter by
> project, status, assignee, priority and overdue, sort by due date, priority or last update, 25 per page with the total
> count. Everything in SQL. The CSV export has to use the same filter function. Only allow sort values from a fixed list.
> What input could break the search?

### What you got

`task_list.py`. For the last question it pointed out that `%` and `_` are wildcards in a SQL search, and that a spreadsheet can
run a cell starting with `=` as a formula.

### What you corrected

Nothing, but I turned both warnings into tests: searching for `%` and exporting a title that starts with `=`.

## Bulk changes

### Prompt

> One bulk endpoint: status move, assign, unassign, or due date. Reuse the single-task functions so the rules can't differ.
> Return ok or a reason for each task. What happens if I move a task and its own blocker to Done in the same request?

### What you got

A loop over the tasks. It admitted that the last question depended on the order.

### What you corrected

I asked it to try rejected tasks again as long as others still succeed. My test selects them in the awkward order.

# Day 3

## Screens

### Prompt

> Build Jinja pages for this Flask app [pasted services and routes]: sign in, dashboard, projects, project, task list, task,
> alerts. Plain CSS and no JavaScript. The pages must call the same service functions as the API. Never work out in a
> template whether a status move is legal, use allowed_moves. Keep the filters in the URL. The same list template must work
> for all tasks, my tasks and a single project.

### What you got

`routes/pages.py` and the templates, with one `_task_list.html` that takes the fixed filters from the page.

### What you corrected

I went through the brief goal by goal and did each one with the mouse. Things I noticed but left until the demo data was in:

- The dashboard tile "Due this week" links to a list of every task, so the numbers do not match.
- The app looks empty without data, so I cannot judge the dashboard yet.

## Edits that nobody made

### Prompt

> Browsers send line breaks in a form as \r\n, but the API stores whatever it is given, usually \n. If I open a task with a
> two-line description and press Save without changing anything, what ends up in the timeline? Show me the smallest fix and
> a test.

### What you got

It confirmed the problem: the timeline would record a description change that nobody made, and history here can never be
removed.

### What you corrected

It wanted to fix this in the page code. I moved the fix into `validate.text`, so every way in stores the same kind of line
break. My first test saved the same form twice and expected no new timeline entry. Later I noticed it would pass even
without the fix, because both saves came from the form. The second test writes the text through the API, saves the form, and
fails without the fix.

## Demo data (this one also came out wrong)

### Prompt

> Write a seed script for a services company: two managers, five members, five projects, one archived. Overdue, blocked and
> finished tasks over eight weeks. Create everything through my real services so the timelines are genuine, and move the clock
> with unittest.mock so they look old.

### What you got

A script that ran without errors.

### What you corrected

I opened the app and read the list as a manager would. Every unfinished task had last moved today, even one created 26 days
ago, because the script used "0 days ago" when I gave no day. It now picks a sensible earlier day.

## Looking for things that mislead people

### Prompt

> Here are screenshots of the dashboard on a laptop and on a phone. What would confuse someone who has never seen this app?
> Only list problems you can point at.

### What you got

On the phone, the weekly bars did not start from the same line, because some date labels took two lines. The menu was also
squeezed into a narrow column.

### What you corrected

Both are fixed in the styles. I also removed the misleading "Due this week" link I had noted earlier.

## Measuring instead of guessing

### Prompt

> Write a script that fills an in-memory database with 12 projects and 120,000 tasks and times the dashboard, search, first
> page and alerts using my real functions.

### What you got

`scripts/measure.py`.

### What you corrected

My own assumption. I had written that search would be the slowest. It is the dashboard.

## Choosing a host

### Prompt

> Recommend how I should host this so its link can be shared. Free tiers only. The data should not disappear between visits.

### What you got

A comparison of Render and PythonAnywhere. Render's free disk is wiped on restart, so SQLite would lose every change.
PythonAnywhere keeps its disk and runs a Flask app as it is.

### What you corrected

My own plan. I had picked Render because the brief names it, without checking what happens to the file.

### Follow-up prompt

> Render's free service also goes to sleep when nobody uses it, and the first visit after that can take about a minute. A
> reviewer opening my link would see nothing happen and might think it is broken. Does PythonAnywhere have the same wait?

It does not: a free PythonAnywhere web app stays awake, and only has to be renewed once a month. That settled it. I switched
to PythonAnywhere (Decision 10), tested the production settings locally first, then checked every page and role on the live
site.
