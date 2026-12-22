from flask import Blueprint, g, jsonify, request

from ..auth import require_manager, require_user
from ..db import get_db
from ..services import tasks
from ..services.task_list import list_tasks
from . import json_body

blueprint = Blueprint("tasks_api", __name__, url_prefix="/api/tasks")
blueprint.before_request(require_user)


@blueprint.get("")
def index():
    return jsonify(list_tasks(get_db(), g.user, request.args))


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
