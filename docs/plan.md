# Plan

## How did you break the work into sessions?

I have four days, Monday 21 to Thursday 24 December, at about three hours a day.

| Day | Goal for the day | Finished when |
|-----|------------------|---------------|
| 1. Mon | Database, sign-in, roles, projects, tasks, status rules, timeline | Tests prove a member cannot do manager things and illegal moves are refused |
| 2. Tue | Alerts, search, filters, bulk changes, CSV, dashboard numbers | Every goal works through the API, with tests |
| 3. Wed | All the screens | Every goal can be done with a mouse |
| 4. Thu | Demo data, checking in a browser, fixes, documents, hosting | A clean copy runs from my written steps |

## What order did you build in, and why that order?

Rules first, screens later. Most of the ten goals are rules the server has to enforce. If I build screens first and a rule
changes, I have to change both.

1. **Tables and permissions.** Everything depends on "who can see this?". Adding it later means checking every query again.
2. **Timeline together with tasks.** Every change has to write history, so I want it there before the first change exists.
3. **Status rules.** They sit in one small file, so they are easy to test alone.

## What did you estimate versus what it actually took?

| Day | Part | Estimate | Actual | What surprised me |
|-----|------|----------|--------|-------------------|
| 1 | Sign-in, projects, roles | 1.5 h | 1.25 h | Nothing |
| 1 | Tasks, status rules, timeline | 1.5 h | 1.75 h | The tests were painfully slow. One SQLite setting fixed it the same evening |

## What did you cut when you ran short?

Nothing yet. If I fall behind, hosting and stretch ideas go first, and the rules go last.
