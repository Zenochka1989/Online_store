from app.db import SessionLocal
from app.models import User

db = SessionLocal()
users = db.query(User).all()
print("Все пользователи в БД:")
for u in users:
    print(f"{u.id} | {u.username} | {u.email}")

def delete_user(username: str):
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    if user:
        db.delete(user)
        db.commit()
        print(f"Пользователь '{username}' удалён")
    else:
        print("Пользователь не найден")
    db.close()


if __name__ == "__main__":
    delete_user("dsfsdf")
