# Plan

## How did you break the work into sessions?

I had four days, Monday 21 to Thursday 24 December, and planned about three hours a day, with hosting on Thursday. Something
came up that meant I had to finish a day early, so Wednesday ran long and took the hosting as well.

| Day | Goal for the day | Finished when |
|-----|------------------|---------------|
| 1. Mon | Database, sign-in, roles, projects, tasks, status rules, timeline | Tests prove a member cannot do manager things and illegal moves are refused |
| 2. Tue | Alerts, search, filters, bulk changes, CSV, dashboard numbers | Every goal works through the API, with tests |
| 3. Wed | All the screens, demo data, checking in a browser, fixes, documents, hosting | Every goal can be done with a mouse, a clean copy runs from my written steps, and the app is reachable at a public address |

## What order did you build in, and why that order?

Rules first, screens later. Most of the ten goals are rules the server has to enforce. If I build screens first and a rule
changes, I have to change both.

1. **Tables and permissions.** Everything depends on "who can see this?". Adding it later means checking every query again.
2. **Timeline together with tasks.** Every change has to write history, so I want it there before the first change exists.
3. **Status rules.** They sit in one small file, so they are easy to test alone.
4. **Alerts.** They only need tasks and due dates.
5. **Search before bulk and CSV.** The export uses the same filter code, so it always matches the list.
6. **Dashboard last on the server.** It only reads what the other parts create.
7. **Screens.** By now the API had stopped changing.
8. **Demo data near the end.** It is created through the real services, so it also tests them.

## What did you estimate versus what it actually took?

| Day | Part | Estimate | Actual | What surprised me |
|-----|------|----------|--------|-------------------|
| 1 | Sign-in, projects, roles | 1.5 h | 1.25 h | Nothing |
| 1 | Tasks, status rules, timeline | 1.5 h | 1.75 h | The tests were painfully slow. One SQLite setting fixed it the same evening |
| 2 | Alerts | 0.5 h | 1 h | My first design failed its test, so I replaced it (Decision 5) |
| 2 | Search, bulk, CSV, dashboard | 2.5 h | 2.25 h | Finishing a task and its blocker together depended on the order |
| 3 | Screens | 3 h | 3.5 h | The task list has far more moving parts than any other page |
| 3 | Demo data, checking, fixes | 1.5 h | 1.75 h | Bugs that only show on a phone or with real data |
| 3 | Documents, measuring | 1 h | 1.25 h | The dashboard is the slowest part, not search |
| 3 | Hosting | 0.5 h | 1.5 h | My first choice, Render, wipes its disk on restart, so I switched hosts (Decision 10) |
| | **Total** | **12 h** | **14.25 h** | |

## What did you cut when you ran short?

In this order:

1. **Every stretch idea except circular blockers.** I kept that one because two tasks waiting on each other could never finish.
2. **A People screen.** A command adds people instead.
3. **Selecting tasks across several pages.** Selection covers one page of 25.
4. **Tests in a real browser.** Mine check the HTML the server returns. I looked at the screens by hand.
