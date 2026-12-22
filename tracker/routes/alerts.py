from flask import Blueprint, g, jsonify

from ..auth import require_user
from ..db import get_db
from ..services.alerts import dismiss_alert, list_alerts

blueprint = Blueprint("alerts_api", __name__, url_prefix="/api/alerts")
blueprint.before_request(require_user)


@blueprint.get("")
def show():
    return jsonify(list_alerts(get_db(), g.user))


@blueprint.post("/<id:task_id>/dismiss")
def dismiss(task_id):
    dismiss_alert(get_db(), g.user, task_id)
    return jsonify(list_alerts(get_db(), g.user))
