from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config


def utc_now():
    """The only place the clock is read, so a script or test can move it."""
    return datetime.now(timezone.utc)


def to_timestamp(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def timestamp():
    return to_timestamp(utc_now())


def today(now=None, tz=config.TIMEZONE):
    return (now or utc_now()).astimezone(ZoneInfo(tz)).date().isoformat()


def add_days(day, days):
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def monday_of(day):
    return add_days(day, -date.fromisoformat(day).weekday())


def start_of_day(day, tz=config.TIMEZONE):
    """The UTC instant at which a calendar day starts in the company's time zone."""
    return to_timestamp(datetime.combine(date.fromisoformat(day), time.min, ZoneInfo(tz)))
