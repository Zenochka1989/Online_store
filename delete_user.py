from deploying_with_container.app.db import SessionLocal
from deploying_with_container.app.models import User, Order, OrderItem
from sqlalchemy.orm import Session
from fastapi import Depends
from deploying_with_container.app.routes.dependencies import get_db, get_current_user_optional

db = SessionLocal()
users = db.query(User).all()
print("All users in the database:")
for u in users:
    print(f"{u.id} | {u.username} | {u.email}")

def delete_user_cascade(db, username: str):
    user_obj = db.query(User).filter(User.username == username).first()
    if not user_obj:
        print("User not found")
        return

    orders = db.query(Order).filter(Order.user_id == user_obj.id).all()
    for order in orders:
        db.query(OrderItem).filter(OrderItem.order_id == order.id).delete()
    db.query(Order).filter(Order.user_id == user_obj.id).delete()
    db.delete(user_obj)
    db.commit()
    print(f"The User {username} and his orders have been deleted")


if __name__ == "__main__":
    delete_user_cascade(db, "Sofia")
    db.close()
