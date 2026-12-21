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
