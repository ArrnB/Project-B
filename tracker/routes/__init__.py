from flask import request

from ..errors import bad_request


def json_body():
    """The request body as a dict. A missing body counts as an empty one."""
    body = request.get_json() if request.data else {}
    if not isinstance(body, dict):
        raise bad_request("The request body must be a JSON object.")
    return body
