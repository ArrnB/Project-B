from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, g, redirect, render_template, request, url_for

from .. import auth, config
from ..db import get_db
from ..errors import AppError, bad_request
from ..services import projects, tasks
from ..services.alerts import count_alerts, dismiss_alert, list_alerts
from ..services.bulk import apply_to_many
from ..services.dashboard import get_dashboard
from ..services.lifecycle import STATUS_LABELS
from ..services.task_list import list_tasks
from ..services.users import list_users

blueprint = Blueprint("pages", __name__)

PRIORITY_LABELS = {"low": "Low", "medium": "Medium", "high": "High", "urgent": "Urgent"}
ORDER_LABELS = {
    "updated:desc": "Recently updated",
    "updated:asc": "Least recently updated",
    "due:asc": "Due soonest",
    "due:desc": "Due latest",
    "priority:desc": "Highest priority",
    "priority:asc": "Lowest priority",
}
FILTERS = ["q", "project", "status", "assignee", "priority", "overdue"]


@blueprint.before_request
def require_sign_in():
    g.user = auth.current_user(get_db())
    if g.user is None and request.endpoint != "pages.sign_in":
        return redirect(url_for("pages.sign_in"))


@blueprint.app_context_processor
def shared_values():
    user = g.get("user")
    return {
        "user": user,
        "is_manager": bool(user) and user["role"] == "manager",
        "alert_count": count_alerts(get_db(), user) if user else 0,
        "status_labels": STATUS_LABELS,
        "priority_labels": PRIORITY_LABELS,
        "move_label": move_label,
    }


def move_label(current, to):
    if current == "blocked":
        return f"Unblock (back to {STATUS_LABELS[to]})"
    if current == "done":
        return "Reopen"
    return "Mark as Blocked" if to == "blocked" else f"Move to {STATUS_LABELS[to]}"


@blueprint.app_template_filter("short_date")
def short_date(day):
    day = date.fromisoformat(day)
    return f"{day.day} {day:%b}"


@blueprint.app_template_filter("long_date")
def long_date(day):
    return f"{short_date(day)} {day[:4]}"


@blueprint.app_template_filter("local_time")
def local_time(timestamp):
    moment = datetime.fromisoformat(timestamp).astimezone(ZoneInfo(config.TIMEZONE))
    return f"{moment.day} {moment:%b, %H:%M}"


# Signing in and out


@blueprint.route("/sign-in", methods=["GET", "POST"])
def sign_in():
    if request.method == "GET":
        return render_template("sign_in.html")
    try:
        _, token = auth.sign_in(get_db(), request.form.get("email"), request.form.get("password"))
    except AppError as error:
        return render_template("sign_in.html", error=error.message), error.status
    return auth.set_session_cookie(redirect(url_for("pages.dashboard")), token)


@blueprint.post("/sign-out")
def sign_out():
    auth.sign_out(get_db())
    response = redirect(url_for("pages.sign_in"))
    response.delete_cookie(auth.COOKIE)
    return response


# Dashboard and alerts


@blueprint.get("/")
def dashboard():
    return render_template("dashboard.html", data=get_dashboard(get_db(), g.user))


@blueprint.get("/alerts")
def alerts():
    return render_template("alerts.html", alerts=list_alerts(get_db(), g.user))


@blueprint.post("/alerts/<id:task_id>/dismiss")
def dismiss(task_id):
    dismiss_alert(get_db(), g.user, task_id)
    return redirect(url_for("pages.alerts"))


# Projects


@blueprint.get("/projects")
def project_index():
    archived = request.args.get("archived") == "true"
    return render_template("projects.html", archived=archived,
                           projects=projects.list_projects(get_db(), g.user, archived=archived))


@blueprint.route("/projects/new", methods=["GET", "POST"])
@auth.require_manager
def new_project():
    def save(form):
        return projects.create_project(get_db(), g.user, form)
    return project_form("New project", {}, save, url_for("pages.project_index"))


@blueprint.route("/projects/<id:project_id>/edit", methods=["GET", "POST"])
@auth.require_manager
def edit_project(project_id):
    def save(form):
        return projects.update_project(get_db(), g.user, project_id, form)
    project = projects.get_active_project(get_db(), g.user, project_id)
    return project_form("Edit project", project, save, url_for("pages.project", project_id=project_id))


def project_form(heading, values, save, cancel_url):
    error, status = None, 200
    if request.method == "POST":
        values = request.form.to_dict()
        try:
            return redirect(url_for("pages.project", project_id=save(values)["id"]))
        except AppError as failure:
            error, status = failure.message, failure.status
    return render_template("project_form.html", heading=heading, values=values, error=error, cancel_url=cancel_url,
                           people=list_users(get_db(), g.user)), status


@blueprint.route("/projects/<id:project_id>", methods=["GET", "POST"])
def project(project_id):
    found = projects.get_project(get_db(), g.user, project_id)
    return render_template("project.html", project=found, **task_list({"project": project_id}))


@blueprint.post("/projects/<id:project_id>/archive")
@auth.require_manager
def archive_project(project_id):
    projects.set_archived(get_db(), g.user, project_id, request.form.get("archived") == "true")
    return redirect(url_for("pages.project", project_id=project_id))


@blueprint.get("/projects/<id:project_id>/team")
@auth.require_manager
def team(project_id):
    found = projects.get_active_project(get_db(), g.user, project_id)
    return render_template("team.html", project=found, people=list_users(get_db(), g.user),
                           member_ids={person["id"] for person in found["members"]})


@blueprint.post("/projects/<id:project_id>/team/<id:user_id>")
@auth.require_manager
def change_team(project_id, user_id):
    change = projects.add_member if request.form.get("change") == "add" else projects.remove_member
    change(get_db(), g.user, project_id, user_id)
    return redirect(url_for("pages.team", project_id=project_id))


# Task lists. The same list serves all tasks, my tasks and one project.


@blueprint.route("/tasks", methods=["GET", "POST"])
def all_tasks():
    return render_template("tasks.html", heading="All tasks", **task_list({}))


@blueprint.route("/my-tasks", methods=["GET", "POST"])
def my_tasks():
    return render_template("tasks.html", heading="My tasks", **task_list({"assignee": g.user["id"]}))


def task_list(fixed):
    """What _task_list.html needs. `fixed` holds filters the page itself decides. A POST is a bulk change."""
    result = bulk_error = None
    if request.method == "POST":
        try:
            result = apply_to_many(get_db(), g.user, read_bulk_change(request.form))
        except AppError as error:
            bulk_error = error.message

    query = {name: request.args[name] for name in FILTERS if request.args.get(name)} | fixed
    order = request.args.get("order") or "updated:desc"
    query["sort"], _, query["dir"] = order.partition(":")
    return {
        "listing": list_tasks(get_db(), g.user, {**query, "page": request.args.get("page")}),
        "query": query,
        "fixed": fixed,
        "order": order,
        "order_labels": ORDER_LABELS,
        "list_url": list_url,
        "select_all": request.method == "GET" and request.args.get("select") == "all",
        "people": list_users(get_db(), g.user),
        "projects": projects.list_projects(get_db(), g.user),
        "result": result,
        "bulk_error": bulk_error,
    }


def list_url(**changes):
    """The current list with the same filters, apart from the given changes."""
    kept = {name: request.args[name] for name in [*FILTERS, "order", "page"] if request.args.get(name)}
    return url_for(request.endpoint, **kept | changes | request.view_args)


def read_bulk_change(form):
    kind = form.get("change")
    due_date = form.get("due_date")
    if kind == "due_date" and not due_date:
        raise bad_request("Choose a due date, or use Clear due date.")
    if kind == "clear_due_date":
        kind, due_date = "due_date", None
    return {
        "task_ids": form.getlist("task_ids"),
        "action": {"type": kind, "to": form.get("to"), "user_id": form.get("user_id"), "due_date": due_date},
    }


# One task


@blueprint.get("/tasks/<id:task_id>")
def task(task_id):
    return task_page(task_id)


def task_page(task_id, error=None, comment=""):
    found = tasks.get_task_with_timeline(get_db(), g.user, task_id)
    waiting_on = [blocker["ref"] for blocker in found["blockers"] if blocker["status"] != "done"]
    page = render_template("task.html", task=found, waiting_on=waiting_on, comment=comment,
                           error=error and error.message)
    return page, error.status if error else 200


@blueprint.post("/tasks/<id:task_id>/status")
def move_task(task_id):
    try:
        tasks.move_task(get_db(), g.user, task_id, request.form.get("to"))
    except AppError as error:
        return task_page(task_id, error)
    return redirect(url_for("pages.task", task_id=task_id))


@blueprint.post("/tasks/<id:task_id>/comments")
def comment_on_task(task_id):
    body = request.form.get("body", "")
    try:
        tasks.add_comment(get_db(), g.user, task_id, body)
    except AppError as error:
        return task_page(task_id, error, comment=body)
    return redirect(url_for("pages.task", task_id=task_id))


@blueprint.post("/tasks/<id:task_id>/delete")
@auth.require_manager
def delete_task(task_id):
    project_id = tasks.get_task(get_db(), g.user, task_id)["project_id"]
    tasks.delete_task(get_db(), g.user, task_id)
    return redirect(url_for("pages.project", project_id=project_id))


@blueprint.route("/projects/<id:project_id>/tasks/new", methods=["GET", "POST"])
def new_task(project_id):
    def save(form):
        return tasks.create_task(get_db(), g.user, {**form, "project_id": project_id})
    found = projects.get_active_project(get_db(), g.user, project_id)
    blank = {"priority": "medium", "assignee_ids": [], "blocker_ids": []}
    return task_form("New task", found, blank, save, url_for("pages.project", project_id=project_id))


@blueprint.route("/tasks/<id:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    def save(form):
        return tasks.update_task(get_db(), g.user, task_id, form)
    found = tasks.get_task(get_db(), g.user, task_id)
    values = {
        **found,
        "assignee_ids": [person["id"] for person in found["assignees"]],
        "blocker_ids": [blocker["id"] for blocker in found["blockers"]],
    }
    return task_form(f"Edit {found['ref']}", projects.get_active_project(get_db(), g.user, found["project_id"]),
                     values, save, url_for("pages.task", task_id=task_id), task=found)


def task_form(heading, project, values, save, cancel_url, task=None):
    error, status = None, 200
    if request.method == "POST":
        values = {name: request.form.get(name) for name in ("title", "description", "priority", "due_date")}
        # type=int drops anything that is not a number, which only a hand-made request could send.
        values |= {name: request.form.getlist(name, type=int) for name in ("assignee_ids", "blocker_ids")}
        try:
            return redirect(url_for("pages.task", task_id=save(values)["id"]))
        except AppError as failure:
            error, status = failure.message, failure.status
    return render_template("task_form.html", heading=heading, project=project, values=values, error=error,
                           cancel_url=cancel_url,
                           choices=tasks.list_blocker_choices(get_db(), project["id"], task)), status
