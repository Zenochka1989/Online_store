from deploying_with_container.app.security import hash_password
from deploying_with_container.app.db import SessionLocal, Base, engine
from deploying_with_container.app.models import User
from deploying_with_container.app.config import settings_env

# def create_admin(username: str, password: str):
#     db = SessionLocal()
#     existing_user = db.query(User).filter(User.username == username).first()
#     if existing_user:
#         if not existing_user.is_admin:
#             existing_user.is_admin = True
#             db.commit()
#             print(f"User '{username}' was updated to admin.")
#         else:
#             print(f"User '{username}' already is admin.")
#     else:
#         hashed_password = bcrypt.hash(password)
#         admin_user = User(
#             username=username,
#             password=hashed_password,
#             is_admin=True,
#         )
#         db.add(admin_user)
#         db.commit()
#         db.refresh(admin_user)
#         print(f" Admin '{username}' created. ID: {admin_user.id}")
#
#     print("\n List all users:")
#     users = db.query(User).all()
#     for user in users:
#         print(f"- ID: {user.id}, Username: {user.username}, Admin: {user.is_admin}")
#     db.close()
#
# if __name__ == "__main__":
#     create_admin("name", "password")




def create_admin_if_not_exists():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    admin_username = settings_env.ADMIN_USERNAME
    admin_email = settings_env.ADMIN_EMAIL
    admin_password = settings_env.ADMIN_PASSWORD.get_secret_value()

    existing_admin = db.query(User).filter(User.email == admin_email).first()

    if not existing_admin:
        admin = User(
            username=admin_username,
            email=admin_email,
            password=hash_password(admin_password),
            country="unknown",
            phone=00000000,
            is_admin=True
        )
        db.add(admin)
        db.commit()
        print(f"Admin user created: {admin_email}")
    else:
        print("Admin already exists")

    db.close()
