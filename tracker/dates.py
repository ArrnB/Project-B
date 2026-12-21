from datetime import datetime, timezone


def utc_now():
    """The only place the clock is read, so a script or test can move it."""
    return datetime.now(timezone.utc)


def to_timestamp(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def timestamp():
    return to_timestamp(utc_now())
