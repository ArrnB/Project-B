from flask import Blueprint, g, jsonify

from ..auth import require_user
from ..db import get_db
from ..services.dashboard import get_dashboard

blueprint = Blueprint("dashboard_api", __name__, url_prefix="/api/dashboard")
blueprint.before_request(require_user)


@blueprint.get("")
def show():
    return jsonify(get_dashboard(get_db(), g.user))
