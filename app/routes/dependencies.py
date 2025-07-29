from app.models import User, Product, ProductSubtype, OrderItem, Order, TrackingEvent
from sqlalchemy.orm import Session
from sqlalchemy import func
from passlib.hash import bcrypt
from fastapi.security import HTTPBasicCredentials, HTTPBasic
from fastapi import HTTPException, Request, Depends
from fastapi.security.utils import get_authorization_scheme_param
from app.db import SessionLocal
from sqlalchemy import func, Integer, cast, String
from apscheduler.schedulers.background import BackgroundScheduler
import base64
from typing import Optional
import json
import os

security = HTTPBasic()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    print("User found:", user)
    if user and bcrypt.verify(password, user.password):
        print("Password verified")
        return user
    print("Authentication failed")
    return None

def current_admin(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    return user

def get_current_user_optional(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if user_id:
        return db.query(User).filter(User.id == user_id).first()

    auth = request.headers.get("Authorization")
    if not auth:
        return None
    scheme, credentials = get_authorization_scheme_param(auth)
    if not credentials or scheme.lower() != "basic":
        return None
    try:
        decoded = base64.b64decode(credentials).decode("utf-8")
        username, password = decoded.split(":", 1)
    except Exception:
        return None
    return authenticate_user(db, username, password)


from sqlalchemy import func


def update_product_popularity(db: Session):
    try:
        purchase_counts = db.query(
            OrderItem.product_id,
            func.sum(OrderItem.quantity).label("purchase_count")
        ).group_by(OrderItem.product_id).subquery()

        # Считаем количество просмотров для каждого товара
        view_counts = db.query(
            cast(TrackingEvent.data["product_id"], String).cast(Integer).label("product_id"),
            func.count().label("view_count")
        ).filter(
            TrackingEvent.event_type == "product_view",
            TrackingEvent.data["product_id"].isnot(None)
        ).group_by("product_id").subquery()

        # Обновляем популярность для всех товаров
        products = db.query(Product).all()
        for product in products:
            # Получаем количество покупок (или 0, если данных нет)
            purchase_data = db.query(purchase_counts.c.purchase_count).filter(
                purchase_counts.c.product_id == product.id
            ).scalar() or 0

            # Получаем количество просмотров (или 0, если данных нет)
            view_data = db.query(view_counts.c.view_count).filter(
                view_counts.c.product_id == product.id
            ).scalar() or 0

            # Рассчитываем новую популярность
            product.popularity = purchase_data * 3 + view_data * 1

        db.commit()

    except Exception as e:
        db.rollback()
        raise e



def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        update_product_popularity,
        'interval',
        hours=1,
        args=[next(get_db())]
    )
    scheduler.start()


def make_cart_key(
        item_id: int,
        name: Optional[str],
        size: Optional[str],
        color: Optional[str]
) -> str:
    return f"{item_id}_{name}_{size or 'default'}_{color or 'default'}"


SETTINGS_FILE = "app/settings/user_settings.json"

def load_settings():
    try:
        with open(SETTINGS_FILE, "r") as f:
           return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_settings(data):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=4)


def sync_subtypes_from_config(db: Session, config_path="user_settings.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    subtypes = config.get("product_subtypes", [])

    for subtype_name in subtypes:
        exists = db.query(ProductSubtype).filter_by(name=subtype_name).first()
        if not exists:
            db.add(ProductSubtype(name=subtype_name))
    db.commit()

base_dir = os.path.dirname(os.path.abspath(__file__))
translations_path = os.path.join(base_dir, "..", "translations", "translations.json")
def get_translations(language_code: str = "ru"):
    with open(translations_path, "r", encoding="utf-8") as f:
        all_translations = json.load(f)
    return all_translations.get(language_code, all_translations["ru"])

