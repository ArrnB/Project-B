from flask import Blueprint, g, jsonify, request

from ..auth import require_manager, require_user
from ..db import get_db
from ..services import projects
from . import json_body

blueprint = Blueprint("projects_api", __name__, url_prefix="/api/projects")
blueprint.before_request(require_user)


@blueprint.get("")
def index():
    return jsonify(projects.list_projects(get_db(), g.user, archived=request.args.get("archived") == "true"))


@blueprint.get("/<id:project_id>")
def show(project_id):
    return jsonify(projects.get_project(get_db(), g.user, project_id))


@blueprint.post("")
@require_manager
def create():
    return jsonify(projects.create_project(get_db(), g.user, json_body())), 201


@blueprint.patch("/<id:project_id>")
@require_manager
def update(project_id):
    return jsonify(projects.update_project(get_db(), g.user, project_id, json_body()))


@blueprint.post("/<id:project_id>/archive")
@require_manager
def archive(project_id):
    return jsonify(projects.set_archived(get_db(), g.user, project_id, True))


@blueprint.post("/<id:project_id>/restore")
@require_manager
def restore(project_id):
    return jsonify(projects.set_archived(get_db(), g.user, project_id, False))


@blueprint.put("/<id:project_id>/members/<id:user_id>")
@require_manager
def add_member(project_id, user_id):
    return jsonify(projects.add_member(get_db(), g.user, project_id, user_id))


@blueprint.delete("/<id:project_id>/members/<id:user_id>")
@require_manager
def remove_member(project_id, user_id):
    return jsonify(projects.remove_member(get_db(), g.user, project_id, user_id))
