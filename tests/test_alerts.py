from tracker.dates import add_days, today


def days_ago(days):
    return add_days(today(), -days)


def count_for(person):
    return len(person.get("/alerts"))


def test_only_unfinished_tasks_past_their_due_date_raise_an_alert(world):
    world.create_task(due_date=days_ago(1))
    world.create_task(due_date=today())
    world.create_task()
    assert count_for(world.member) == 1
    assert count_for(world.outsider) == 0


def test_only_an_assignee_can_dismiss_and_only_for_themselves(world):
    task = world.create_task(due_date=days_ago(3), assignee_ids=[world.member.id])
    assert world.manager.call("POST", f"/alerts/{task['id']}/dismiss").status == 409
    assert world.member.call("POST", f"/alerts/{task['id']}/dismiss").status == 200
    assert count_for(world.member) == 0
    assert count_for(world.manager) == 1


def test_a_dismissed_alert_returns_after_any_due_date_change_even_back_to_the_original_date(world):
    member = world.member
    task = world.create_task(due_date=days_ago(3), assignee_ids=[member.id])
    path = f"/tasks/{task['id']}"
    member.call("POST", f"/alerts/{task['id']}/dismiss")

    member.call("PATCH", path, {"title": "Renamed"})
    assert count_for(member) == 0

    member.call("PATCH", path, {"due_date": add_days(today(), 5)})
    assert count_for(member) == 0
    member.call("PATCH", path, {"due_date": days_ago(3)})
    assert count_for(member) == 1
