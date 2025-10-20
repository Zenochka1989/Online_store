from pydantic import BaseModel
from typing import Optional, Dict, Any
from pydantic import BaseModel, constr, EmailStr
from datetime import datetime
from enum import Enum

class RegisterForm(BaseModel):
    username: constr(min_length=3)
    password: constr(min_length=6)
    email: EmailStr
    country: str
    phone: constr(min_length=10)


class TrackingEventCreate(BaseModel):
    event_type: str
    timestamp: datetime
    data: Optional[dict[str, Any]]
    user_agent: Optional[str]
    page: Optional[str]
    time_spent: Optional[float] = 0
    product_id: Optional[int]


class Geo(BaseModel):
    ip: str
    network: str
    version: str
    city: Optional[str]
    region: Optional[str]
    region_code: Optional[str]
    country: str
    country_name: str
    country_code: str
    country_code_iso3: str
    country_capital: Optional[str]
    country_tld: Optional[str]
    continent_code: Optional[str]
    in_eu: Optional[bool]
    postal: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    timezone: Optional[str]
    utc_offset: Optional[str]
    country_calling_code: Optional[str]
    currency: Optional[str]
    currency_name: Optional[str]
    languages: Optional[str]
    country_area: Optional[float]
    country_population: Optional[int]
    asn: Optional[str]
    org: Optional[str]

class Data(BaseModel):
    geo: Geo
    page: str


class OrderStatusEnum(str, Enum):
    cart = "cart"
    placed = "placed"
    paid = "paid"
    shipped = "shipped"
    delivered = "delivered"
    canceled = "canceled"

class UpdateOrderStatus(BaseModel):
    status: str
    comment: str | None = None


class ReviewCreate(BaseModel):
    product_id: int
    rating: float
    comment: Optional[str]

class ReviewResponse(BaseModel):
    id: int
    user_id: int
    rating: float
    comment: Optional[str]

    class Config:
        from_attributes = True

class StockItem(BaseModel):
    id: int
    stock: int
