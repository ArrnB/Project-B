from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.routing import IntegerConverter

from . import config
from .db import close_db, open_database
from .errors import AppError
from .routes import alerts, dashboard, pages, projects, session, tasks, users
from .validate import MAX_ID


class IdConverter(IntegerConverter):
    def __init__(self, url_map):
        super().__init__(url_map, min=1, max=MAX_ID)


def create_app(db_file=None):
    app = Flask(__name__)
    app.config["DB_FILE"] = db_file or config.DB_FILE
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024
    app.json.sort_keys = False
    app.url_map.converters["id"] = IdConverter

    open_database(app.config["DB_FILE"]).close()
    app.teardown_appcontext(close_db)

    for module in (session, users, projects, tasks, alerts, dashboard, pages):
        app.register_blueprint(module.blueprint)
    app.register_error_handler(AppError, lambda error: error_response(error.status, error.message))
    app.register_error_handler(HTTPException, handle_http_error)
    return app


def handle_http_error(error):
    # Redirects are HTTPExceptions too, and must pass through untouched.
    if error.code is None or error.code < 400:
        return error
    messages = {
        400: "The request is not valid.",
        404: "Nothing exists at this address.",
        500: "Something went wrong on the server.",
    }
    return error_response(error.code, messages.get(error.code, error.description))


def error_response(status, message):
    if request.path.startswith("/api/"):
        return jsonify(error=message), status
    return render_template("error.html", message=message), status
