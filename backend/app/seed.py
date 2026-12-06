import uuid

from sqlalchemy import select

from .auth import hash_password
from .config import settings
from .models import User

TENANT_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
USERS = [
    ("employee1@demo.test", "Employee One", "employee"),
    ("employee2@demo.test", "Employee Two", "employee"),
    ("reviewer@demo.test", "Reviewer", "reviewer"),
    ("approver@demo.test", "Approver", "approver"),
]


def seed(db):
    if db.scalar(select(User.id).limit(1)):
        return
    pw = hash_password(settings.SEED_PASSWORD)
    for email, name, role in USERS:
        db.add(User(tenant_id=TENANT_ID, email=email, name=name, role=role, password_hash=pw))
    db.commit()
