import re
from datetime import date

from .errors import bad_request

PRIORITIES = ["low", "medium", "high", "urgent"]
MAX_ID = 2**53 - 1


def text(value, label, max_length=200, required=True):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise bad_request(f"{label} must be text.")
    # Browsers send form line breaks as \r\n. Storing one style stops unchanged text looking edited.
    value = value.replace("\r\n", "\n").strip()
    if required and not value:
        raise bad_request(f"{label} is required.")
    if len(value) > max_length:
        raise bad_request(f"{label} must be {max_length} characters or fewer.")
    return value


def one_of(value, allowed, label):
    if value not in allowed:
        raise bad_request(f"{label} must be one of: {', '.join(allowed)}.")
    return value


def parse_id(value, label="Id"):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,16}", value):
        value = int(value)
    # type() rather than isinstance(), because True counts as an int in Python.
    if type(value) is not int or not 1 <= value <= MAX_ID:
        raise bad_request(f"{label} is not valid.")
    return value


def id_list(value, label):
    if not isinstance(value, list):
        raise bad_request(f"{label} must be a list.")
    return list(dict.fromkeys(parse_id(item, label) for item in value))


def optional_date(value, label):
    if value is None or value == "":
        return None
    try:
        # fromisoformat() alone also accepts forms such as 20261224.
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        pass
    raise bad_request(f"{label} must be a real date in YYYY-MM-DD format.")


def project_key(value):
    key = text(value, "Key", max_length=6).upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]{1,5}", key):
        raise bad_request("Key must be 2 to 6 letters or digits and start with a letter.")
    return key
