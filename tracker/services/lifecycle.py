from ..errors import conflict

STATUS_LABELS = {
    "backlog": "Backlog",
    "in_progress": "In Progress",
    "in_review": "In Review",
    "blocked": "Blocked",
    "done": "Done",
}
STATUSES = list(STATUS_LABELS)

NEXT = {
    "backlog": ["in_progress"],
    "in_progress": ["in_review", "blocked"],
    "in_review": ["done", "blocked"],
    "done": ["in_progress"],
}


def _structural_moves(task):
    return [task["blocked_from"]] if task["status"] == "blocked" else NEXT[task["status"]]


def legal_moves(task, unfinished_blockers):
    return [to for to in _structural_moves(task) if to != "done" or not unfinished_blockers]


def assert_move_is_legal(task, to, unfinished_blockers):
    current = STATUS_LABELS[task["status"]]
    if task["status"] == to:
        raise conflict(f"This task is already {current}.")

    moves = _structural_moves(task)
    if to not in moves:
        allowed = " or ".join(STATUS_LABELS[status] for status in moves)
        raise conflict(f"A task cannot move from {current} to {STATUS_LABELS[to]}. "
                       f"From {current} it can go to {allowed}.")
    if to == "done" and unfinished_blockers:
        refs = ", ".join(blocker["ref"] for blocker in unfinished_blockers)
        raise conflict(f"This task cannot be Done until its blocking tasks are finished: {refs}.")
