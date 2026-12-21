from flask import Blueprint, g, jsonify

from ..auth import require_user
from ..db import get_db
from ..services.users import list_users

blueprint = Blueprint("users_api", __name__, url_prefix="/api/users")
blueprint.before_request(require_user)


@blueprint.get("")
def show():
    return jsonify(list_users(get_db(), g.user))
