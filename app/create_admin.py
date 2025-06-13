from passlib.hash import bcrypt
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import User

def create_admin(username: str, password: str):
    db = SessionLocal()
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        if not existing_user.is_admin:
            existing_user.is_admin = True
            db.commit()
            print(f"User '{username}' was updated to admin.")
        else:
            print(f"User '{username}' already is admin.")
    else:
        hashed_password = bcrypt.hash(password)
        admin_user = User(
            username=username,
            password=hashed_password,
            is_admin=True,
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        print(f" Admin '{username}' created. ID: {admin_user.id}")

    print("\n List all users:")
    users = db.query(User).all()
    for user in users:
        print(f"- ID: {user.id}, Username: {user.username}, Admin: {user.is_admin}")
    db.close()

if __name__ == "__main__":
    create_admin("Roman", "121080Atma")