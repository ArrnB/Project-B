from flask import Blueprint, Response, g, jsonify, request

from ..auth import require_manager, require_user
from ..db import get_db
from ..services import tasks
from ..services.bulk import apply_to_many
from ..services.task_list import export_csv, list_tasks
from . import json_body

blueprint = Blueprint("tasks_api", __name__, url_prefix="/api/tasks")
blueprint.before_request(require_user)


@blueprint.get("")
def index():
    return jsonify(list_tasks(get_db(), g.user, request.args))


@blueprint.get("/export.csv")
def export():
    # The leading mark tells Excel that the file is UTF-8.
    content = "\ufeff" + export_csv(get_db(), g.user, request.args)
    return Response(content, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=tasks.csv"})


@blueprint.post("/bulk")
def bulk():
    return jsonify(apply_to_many(get_db(), g.user, json_body()))


@blueprint.post("")
def create():
    return jsonify(tasks.create_task(get_db(), g.user, json_body())), 201


@blueprint.get("/<id:task_id>")
def show(task_id):
    return jsonify(tasks.get_task_with_timeline(get_db(), g.user, task_id))


@blueprint.patch("/<id:task_id>")
def update(task_id):
    return jsonify(tasks.update_task(get_db(), g.user, task_id, json_body()))


@blueprint.post("/<id:task_id>/status")
def move(task_id):
    return jsonify(tasks.move_task(get_db(), g.user, task_id, json_body().get("to")))


@blueprint.post("/<id:task_id>/comments")
def comment(task_id):
    return jsonify(tasks.add_comment(get_db(), g.user, task_id, json_body().get("body"))), 201


@blueprint.delete("/<id:task_id>")
@require_manager
def delete(task_id):
    tasks.delete_task(get_db(), g.user, task_id)
    return "", 204
