from datetime import datetime

from tracker.dates import add_days, monday_of, start_of_day, today


def total(person, query=""):
    return person.get(f"/tasks{query}")["total"]


def titles(person, query):
    return [task["title"] for task in person.get(f"/tasks{query}")["items"]]


def test_search_filters_and_visibility_are_applied_by_the_server(world):
    member = world.member
    world.create_task(title="Fix login", priority="urgent", due_date=add_days(today(), -2), assignee_ids=[member.id])
    world.create_task(title="Write copy", description="Mention the LOGIN page")
    world.create_task(title="100% coverage")
    assert total(member, "?q=login") == 2
    assert total(member, "?q=%25") == 1
    assert total(member, "?overdue=true") == 1
    assert total(member, f"?assignee={member.id}&priority=urgent") == 1
    assert total(member, "?assignee=none") == 2
    assert total(world.outsider) == 0
    assert member.call("GET", "/tasks?sort=nonsense").status == 400


def test_pagination_reports_the_full_number_of_matches(world):
    for number in range(27):
        world.create_task(title=f"Task {number}")
    second = world.member.get("/tasks?page=2")
    assert (second["total"], second["pages"], len(second["items"])) == (27, 2, 2)


def test_sorting_puts_tasks_without_a_due_date_last_and_ranks_priority(world):
    world.create_task(title="none", priority="high")
    world.create_task(title="later", due_date="2030-02-01", priority="low")
    world.create_task(title="sooner", due_date="2030-01-01", priority="urgent")
    assert titles(world.member, "?sort=due&dir=asc") == ["sooner", "later", "none"]
    assert titles(world.member, "?sort=due&dir=desc") == ["later", "sooner", "none"]
    assert titles(world.member, "?sort=priority") == ["sooner", "none", "later"]


def test_csv_export_follows_the_filter_and_neutralises_formulas(world):
    world.create_task(title='=HYPERLINK("bad")', priority="high")
    world.create_task(title="Not exported", priority="low")
    exported = world.member.call("GET", "/tasks/export.csv?priority=high").text
    assert '"\'=HYPERLINK(""bad"")"' in exported
    assert "Not exported" not in exported


def test_weeks_start_on_monday_at_midnight_in_the_company_time_zone():
    assert monday_of("2026-12-27") == "2026-12-21"
    assert monday_of("2026-12-21") == "2026-12-21"
    assert start_of_day("2026-12-21", "Asia/Kolkata") == "2026-12-20T18:30:00.000Z"
    assert today(datetime.fromisoformat("2026-12-20T20:00:00Z"), "Asia/Kolkata") == "2026-12-21"
