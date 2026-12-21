from flask import Blueprint, g, jsonify

from ..auth import COOKIE, require_user, set_session_cookie, sign_in, sign_out
from ..db import get_db
from . import json_body

blueprint = Blueprint("session_api", __name__, url_prefix="/api/session")


@blueprint.post("")
def create():
    body = json_body()
    user, token = sign_in(get_db(), body.get("email"), body.get("password"))
    return set_session_cookie(jsonify(user), token)


@blueprint.get("")
def show():
    require_user()
    return jsonify(g.user)


@blueprint.delete("")
def destroy():
    sign_out(get_db())
    response = jsonify()
    response.delete_cookie(COOKIE)
    return response, 204
