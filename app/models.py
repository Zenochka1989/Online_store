from sqlalchemy import Column, DateTime, ForeignKey, Boolean, Integer, String, JSON
from app.db import Base
import datetime
from sqlalchemy.orm import relationship
from typing import Optional


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    country = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    price = Column(Integer, nullable=False)
    image_url = Column(String)
    description = Column(String)
    is_deleted = Column(Boolean, default=False)
    image_urls = Column(String)
    popularity = Column(Integer)
    size = Column(String)
    color = Column(String)
    stock = Column(Integer)


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer)
    size = Column(String, nullable=True)
    color = Column(String, nullable=True)

class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    product_id = Column(Integer, ForeignKey("products.id"))
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, index=True, nullable=False)
    timestamp = Column(String)
    user_agent = Column(String)
    client_ip = Column(String)
    data = Column(JSON)
    received_at = Column(DateTime, default=datetime.datetime.utcnow)
    page = Column(String, nullable=False, index=True)
    time_spent = Column(Integer)
