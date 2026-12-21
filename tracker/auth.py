import hashlib
import hmac
import secrets
from datetime import timedelta
from functools import wraps

from flask import g, request

from . import config, dates
from .db import get_db
from .errors import forbidden, unauthorized

COOKIE = "tracker_session"


def _hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _scrypt(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)


def hash_password(password):
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


def _password_matches(password, stored):
    salt, expected = (bytes.fromhex(part) for part in stored.split(":"))
    return hmac.compare_digest(_scrypt(password, salt), expected)


DUMMY_HASH = hash_password("no such user")


def sign_in(db, email, password):
    """Checks the password, starts a session and returns the user and the session token."""
    user = db.execute("SELECT * FROM users WHERE email = ?", (str(email or "").strip(),)).fetchone()
    # Always hash once, so response time does not reveal which emails exist.
    matches = _password_matches(str(password or ""), user["password_hash"] if user else DUMMY_HASH)
    if not user or not matches:
        raise unauthorized("Email or password is incorrect.")

    token = secrets.token_hex(32)
    expires = dates.utc_now() + timedelta(days=config.SESSION_DAYS)
    db.execute("DELETE FROM sessions WHERE expires_at < ?", (dates.timestamp(),))
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
               (_hash_token(token), user["id"], dates.to_timestamp(expires)))
    return _public_user(user), token


def sign_out(db):
    token = request.cookies.get(COOKIE)
    if token:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))


def set_session_cookie(response, token):
    response.set_cookie(COOKIE, token, max_age=config.SESSION_DAYS * 86_400, httponly=True,
                        samesite="Lax", secure=config.SECURE_COOKIES)
    return response


def current_user(db):
    token = request.cookies.get(COOKIE)
    user = token and db.execute("""
        SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ? AND s.expires_at > ?""", (_hash_token(token), dates.timestamp())).fetchone()
    return _public_user(user) if user else None


def require_user():
    """Runs before every protected API request."""
    g.user = current_user(get_db())
    if g.user is None:
        raise unauthorized("Please sign in.")


def require_manager(view):
    @wraps(view)
    def checked(*args, **kwargs):
        if g.user["role"] != "manager":
            raise forbidden("Only managers can do this.")
        return view(*args, **kwargs)
    return checked


def _public_user(user):
    return {name: user[name] for name in ("id", "name", "email", "role")}
