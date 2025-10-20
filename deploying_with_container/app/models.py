from sqlalchemy import Column, DateTime, ForeignKey, Boolean, Text, Float, Integer, String, JSON
from deploying_with_container.app.db import Base
import datetime
import enum
from sqlalchemy.orm import relationship



class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    country = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)

    favorites = relationship("Favorite", back_populates="user")
    reviews = relationship("Review", back_populates="user")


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
    product_subtype_id = Column(Integer, ForeignKey("product_subtypes.id"))
    subtype_id = Column(Integer, ForeignKey("subtypes.id"))

    subtype = relationship("Subtype", back_populates="products")
    product_subtype = relationship("ProductSubtype", back_populates="products")
    favorited_by = relationship("Favorite", back_populates="product")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    rating = Column(Float, nullable=False)
    comment = Column(Text, nullable=True)
    media_path = Column(String, nullable=True)

    product = relationship("Product", back_populates="reviews")
    user = relationship("User", back_populates="reviews")


class OrderStatusEnum(str, enum.Enum):
    cart = "cart"
    placed = "placed"
    paid = "paid"
    shipped = "shipped"
    delivered = "delivered"
    canceled = "canceled"

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    customer_id = Column(Integer, ForeignKey("customers.id"))
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default=OrderStatusEnum.cart.value)

    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    tracking_history = relationship("OrderTracking", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    quantity = Column(Integer)
    size = Column(String, nullable=True)
    color = Column(String, nullable=True)

    product = relationship("Product", backref="order_items")
    order = relationship("Order", back_populates="items")


class OrderTracking(Base):
    __tablename__ = "order_tracking"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"))
    status = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    comment = Column(String, nullable=True)

    order = relationship("Order", back_populates="tracking_history")

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    email = Column(String, nullable=True)
    address = Column(String, nullable=False)
    city = Column(String, nullable=False)
    comment = Column(String, nullable=True)

    orders = relationship("Order", back_populates="customer")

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

    geo = Column(JSON, nullable=True)
    country = Column(String, nullable=True)
    region = Column(String, nullable=True)


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("products.id"))

    user = relationship("User", back_populates="favorites")
    product = relationship("Product", back_populates="favorited_by")


class Subtype(Base):
    __tablename__ = "subtypes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String, nullable=True)

    products = relationship("Product", back_populates="subtype")

class ProductSubtype(Base):
    __tablename__ = "product_subtypes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)

    products = relationship("Product", back_populates="product_subtype")

