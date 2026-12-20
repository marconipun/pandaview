"""Create or update the demo users. Safe to run more than once.

Run from backend/:  python -m app.seed
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.demo import DEMO_PASSWORD, DEMO_USERS
from app.models import User
from app.security import hash_password


def seed_demo_users(db: Session) -> int:
    created = 0
    for data in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == data["email"]))
        if user is None:
            user = User(email=data["email"], password_hash=hash_password(DEMO_PASSWORD))
            db.add(user)
            created += 1
        user.name = data["name"]
        user.role = data["role"]
        user.phone = data.get("phone")
        user.trade_type = data.get("trade_type")
    db.commit()
    return created


if __name__ == "__main__":
    with SessionLocal() as session:
        n = seed_demo_users(session)
    print(f"Demo users ready ({n} created). Password for all: {DEMO_PASSWORD}")
