"""Adds a person: NEW_PASSWORD=... python -m scripts.add_user "Full Name" email@example.com member"""
import os
import sys

from tracker import config
from tracker.db import open_database
from tracker.errors import AppError
from tracker.services.users import create_user

if len(sys.argv) != 4 or not os.environ.get("NEW_PASSWORD"):
    sys.exit(__doc__)
name, email, role = sys.argv[1:]
try:
    create_user(open_database(config.DB_FILE), name, email, os.environ["NEW_PASSWORD"], role)
except AppError as error:
    sys.exit(error.message)
print(f"Created {role} {email}")
