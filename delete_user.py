from deploying_with_container.app.db import SessionLocal
from deploying_with_container.app.models import User

db = SessionLocal()
users = db.query(User).all()
print("All users in the database:")
for u in users:
    print(f"{u.id} | {u.username} | {u.email}")

def delete_user(username: str):
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    if user:
        db.delete(user)
        db.commit()
        print(f"User '{username}' deleted")
    else:
        print("User not found")
    db.close()


if __name__ == "__main__":
    delete_user("dsfsdf")
