from .. import validate as check
from ..errors import AppError, bad_request
from .lifecycle import STATUSES
from .tasks import add_assignee, get_task, move_task, remove_assignee, update_task

MAX_TASKS = 200


def apply_to_many(db, user, data):
    task_ids = check.id_list(data.get("task_ids"), "Tasks")
    if not task_ids:
        raise bad_request("Select at least one task.")
    if len(task_ids) > MAX_TASKS:
        raise bad_request(f"Select {MAX_TASKS} tasks or fewer.")
    apply = _read_action(db, user, data.get("action"))

    results = {}
    pending = task_ids
    progressed = True
    # Retry rejected tasks while others succeed: finishing a blocker can make its dependents legal.
    while pending and progressed:
        for task_id in pending:
            results[task_id] = _attempt(db, user, task_id, apply)
        rejected = [task_id for task_id in pending if not results[task_id]["ok"]]
        progressed = len(rejected) < len(pending)
        pending = rejected

    ordered = [results[task_id] for task_id in task_ids]
    succeeded = sum(result["ok"] for result in ordered)
    return {"succeeded": succeeded, "rejected": len(ordered) - succeeded, "results": ordered}


def _read_action(db, user, action):
    action = action if isinstance(action, dict) else {}
    match action.get("type"):
        case "status":
            to = check.one_of(action.get("to"), STATUSES, "Status")
            return lambda task_id: move_task(db, user, task_id, to)
        case "assign":
            user_id = check.parse_id(action.get("user_id"), "Person")
            return lambda task_id: add_assignee(db, user, task_id, user_id)
        case "unassign":
            user_id = check.parse_id(action.get("user_id"), "Person")
            return lambda task_id: remove_assignee(db, user, task_id, user_id)
        case "due_date":
            due_date = check.optional_date(action.get("due_date"), "Due date")
            return lambda task_id: update_task(db, user, task_id, {"due_date": due_date})
    raise bad_request("Choose a status move, an assignee change or a due date.")


def _attempt(db, user, task_id, apply):
    label = {"ref": f"#{task_id}", "title": ""}
    try:
        task = get_task(db, user, task_id)
        label = {"ref": task["ref"], "title": task["title"]}
        apply(task_id)
        return {"task_id": task_id, **label, "ok": True}
    except AppError as error:
        return {"task_id": task_id, **label, "ok": False, "reason": error.message}
