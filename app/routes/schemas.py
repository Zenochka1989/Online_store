from pydantic import BaseModel
from typing import Optional, Dict, Any
from pydantic import BaseModel, constr, EmailStr
from datetime import datetime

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



