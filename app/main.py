from fastapi import FastAPI, Query, UploadFile, File, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY
from app.routes import shop
from app.routes.schemas import RegisterForm, TrackingEventCreate
from app.models import User, Product, Order, OrderItem, TrackingEvent
from app.routes.dependencies import get_db, get_current_user_optional, current_admin
from app.security import verify_password, hash_password, create_reset_token, verify_reset_token, send_reset_email
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.wsgi import WSGIMiddleware
from dashboard import app_dash
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from sqlalchemy.orm import joinedload
from PIL import Image
from io import BytesIO
from pathlib import Path
from typing import List, Optional, Dict, Any
from uuid import uuid4
import stripe
from sqlalchemy.sql import or_
import shutil
from dotenv import load_dotenv
import os
from sqlalchemy import asc, desc
import pandas as pd
from pydantic import BaseModel, constr, EmailStr, ValidationError
import requests
import logging
from operator import attrgetter


app = FastAPI()
security = HTTPBasic()
app.add_middleware(SessionMiddleware, secret_key="6iul1989")
templates = Jinja2Templates(directory="app/templates")
stripe.api_key = "sk_test_51ROZttIZaqmeIZrs7oLyBDGa8IGcChmrb1ChSi7a9PxOCtorW88UKCtoQY9radX3rUsc1J73XC3cASQbpEBi25lX00OGZRXrFd"
app.include_router(shop.router)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "static/uploads"
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/dashboard", WSGIMiddleware(app_dash))
load_dotenv()
STRIPE_PUBLIC_KEY = os.getenv("STRIPE_PUBLIC_KEY")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()

    for error in errors:
        if 'input' in error and isinstance(error['input'], bytes):
            try:
                error['input'] = error['input'].decode('utf-8')
            except Exception:
                error['input'] = str(error['input'])

    raw_body = await request.body()
    try:
        decoded_body = raw_body.decode('utf-8')
    except Exception:
        decoded_body = str(raw_body)

    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": errors,
            "body": decoded_body
        },
    )
@app.get("/", response_class=HTMLResponse)
def homepage(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_optional)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    products = db.query(Product).filter(Product.is_deleted == False).all()
    logged_out = request.query_params.get("logged_out")
    return templates.TemplateResponse("home.html", {
        "request": request,
        "user": user,
        "username": user.username if user else None,
        "products": products,
        "logged_out": logged_out
    })

@app.get("/admin/add-product")
def form_add_product(request: Request, user: User = Depends(current_admin)):
    return templates.TemplateResponse("add_product.html", {"request": request})


@app.post("/admin/add-product")
async def add_product(
    name: str = Form(...),
    price: float = Form(...),
    size: str = Form(None),
    color: str = Form(None),
    stock: int = Form(0),
    description: str = Form(...),
    images: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_admin)
):
    filenames = []
    for image in images:
        ext = image.filename.split('.')[-1]
        new_filename = f"{uuid4().hex[:8]}.{ext}"
        file_path = UPLOAD_DIR / new_filename
        with open(file_path, "wb") as f:
            f.write(await image.read())
        filenames.append(new_filename)


    image_urls = ";".join(filenames)

    existing_product = db.query(Product).filter(
        Product.name == name,
        Product.color == color,
        Product.size == size
    ).first()

    if existing_product:
        raise HTTPException(status_code=400, detail="Такой товар уже существует в каталоге.")

    new_product = Product(
        name=name,
        description=description,
        price=price,
        image_urls=image_urls,
        size=size,
        color=color,
        stock=stock,
        is_deleted=False
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    return RedirectResponse(url="/", status_code=303)

@app.get("/catalog", response_class=HTMLResponse)
def catalog_view(
    request: Request,
    db: Session = Depends(get_db),
    q: str = Query("", alias="search"),
    color: str = Query("", alias="color"),
    size: str = Query("", alias="size"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    sort: str = Query("", alias="sort"),
    price_min: float = Query(None),
    price_max: float = Query(None),
    stock: Optional[str] = Query(None),
    search: str = ""
):
    skip = (page - 1) * limit
    query_set = db.query(Product)

    if search:
        query_set = query_set.filter(
            Product.name.ilike(f"%{search}%") | Product.description.ilike(f"%{search}%")
        )

    if q:
        query_set = query_set.filter(
            or_(
                Product.name.contains(q),
                Product.description.contains(q)
            )
        )


    if price_min is not None:
        query_set = query_set.filter(Product.price >= price_min)
    if price_max is not None:
        query_set = query_set.filter(Product.price <= price_max)

    if sort == "price_asc":
        query_set = query_set.order_by(asc(Product.price))
    elif sort == "price_desc":
        query_set = query_set.order_by(desc(Product.price))
    elif sort == "popularity_desc":
        query_set = query_set.order_by(desc(Product.popularity))
    else:
        query_set = query_set.order_by(Product.id)
    all_variants = query_set.all()

    # Фильтрация продуктов по цвету/размеру через ProductVariant
    if color:
        product_ids_with_color = {
            v.id for v in db.query(Product).filter_by(color=color).all()
        }
        query_set = query_set.filter(Product.id.in_(product_ids_with_color))

    if size:
        product_ids_with_size = {
            v.id for v in db.query(Product).filter_by(size=size).all()
        }
        query_set = query_set.filter(Product.id.in_(product_ids_with_size))

    stock_int: Optional[int] = None
    if stock is not None:
        if stock == "":
            stock_int = None
        else:
            try:
                stock_int = int(stock)
            except ValueError:
                raise HTTPException(status_code=400, detail="stock должен быть целым")

    if stock_int is not None:
        query_set = query_set.filter(Product.stock >= stock)

    all_sizes = sorted(set(v.size for v in all_variants if v.size))
    all_colors = sorted(set(v.color for v in all_variants if v.color))


    total = query_set.count()
    products = query_set.offset(skip).limit(limit).all()
    pages = (total + limit - 1) // limit



    return templates.TemplateResponse("catalog.html", {
            "request": request,
            "products": products,
            "total": total,
            "page": page,
            "pages": pages,
            "search": q,
            "sort": sort,
            "selected_color": color,
            "selected_size": size,
            "price_min": price_min,
            "price_max": price_max,
            "all_sizes": all_sizes,
            "all_colors": all_colors,
            "stock": stock
        })







@app.get("/api/products")
async def get_products(
    db: Session = Depends(get_db),
    q: str = Query("", alias="search"),
    skip: int = 0,
    limit: int = Query(10, ge=1)
):
    query = db.query(Product)
    if q:
        query = query.filter(or_(Product.name.contains(q), Product.description.contains(q)))
    products = query.offset(skip).limit(limit).all()
    total = query.count()
    return {"products": products, "total": total}



@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login_get(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
async def login_post(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=303)


@app.get("/forgot_password", response_class=HTMLResponse)
async def forgot_password_get(request: Request):
    return templates.TemplateResponse("forgot_password.html", {"request": request})


@app.post("/forgot_password")
async def forgot_password_post(
        email: str = Form(...),
        db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return RedirectResponse(url="/register", status_code=303)
    else:
        token = create_reset_token(user.id)
        reset_link = f"http://localhost:8000/reset-password?token={token}"

        # Здесь должна быть отправка email
        send_reset_email(email, reset_link)

    return RedirectResponse(url="/forgot_password", status_code=303)


@app.get("/reset-password", response_class=HTMLResponse)
async def reset_password_get(request: Request, token: str):
    return templates.TemplateResponse("reset_password.html", {"request": request, "token": token})


@app.post("/reset-password")
async def reset_password_post(token: str = Form(...), new_password: str = Form(...), db: Session = Depends(get_db)):
    user_id = verify_reset_token(token)
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    user = db.query(User).get(user_id)
    user.password = hash_password(new_password)
    db.commit()
    return RedirectResponse(url="/login", status_code=303)


@app.get("/register", response_class=HTMLResponse)
async def get_register(request: Request):
    return templates.TemplateResponse("register.html", {"request": request, "errors": None})


@app.post("/register", response_class=HTMLResponse)
async def post_register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    email: str = Form(...),
    country: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        form = RegisterForm(
            username=username,
            password=password,
            email=email,
            country=country,
            phone=phone
        )

        hashed_password = bcrypt.hash(password)


        new_user = User(
            username=username,
            password=hashed_password,
            email=email,
            country=country,
            phone=phone
        )

        try:
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
        except IntegrityError:
            db.rollback()
            errors = {"username": "Имя или email уже используется"}
            return templates.TemplateResponse("register.html", {
                "request": request,
                "errors": errors,
                "form_data": form.dict()
            })

        request.session["username"] = new_user.id
        request.session["username"] = new_user.username
        request.session["user"] = {"is_admin": new_user.is_admin}

        return RedirectResponse(url="/", status_code=303)

    except ValidationError as e:
        errors = {err["loc"][0]: err["msg"] for err in e.errors()}
        return templates.TemplateResponse("register.html", {
            "request": request,
            "errors": errors,
            "form_data": {
                "username": username,
                "email": email,
                "country": country,
                "phone": phone
            }
        })


@app.post("/create-payment-intent")
async def create_payment_intent(request: Request):
    cart = request.session.get("cart", {})
    import pprint
    pprint.pprint(cart)

    if not cart:
        return JSONResponse(status_code=400, content={"error": " The cart is empty"})

    total_amount = 0

    for key, item in cart.items():
        price = item.get("price", 0)  # убедитесь, что цена есть
        quantity = item.get("quantity", 1)
        total_amount += price * quantity

    # Stripe принимает сумму в копейках (или центах)
    total_amount_cents = int(total_amount * 100)

    try:
        intent = stripe.PaymentIntent.create(
            amount=total_amount_cents,
            currency="rub",
            payment_method_types=["card"]
        )

        return {"client_secret": intent.client_secret}

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/contact", response_class=HTMLResponse)
def get_contact(request: Request):
    return templates.TemplateResponse("contact.html", {"request": request})


# BOT_TOKEN = "7322787360:AAHw6ap5YMqN8aCQBXUZXhe0AkE_FXJnSgM"
# CHAT_ID = "7872381406"  # можно узнать через @userinfobot в Telegram

# @app.post("/order_delivery")
# async def order_delivery(
#     request: Request,
#     name: str = Form(...),
#     address: str = Form(...),
#     phone: str = Form(...),
#     price: Optional[int] = None
# ):
#     cart = request.session.get("cart", {})
#
#     if not cart:
#         return templates.TemplateResponse("cart.html", {
#             "request": request,
#             "error": "The cart is empty. Order is unable"
#         })
#
#     cart_items = []
#     for item_name, item_data in cart.items():
#         cart_items.append({
#             "name": item_name,
#             "price": item_data["price"],
#             "quantity": item_data["quantity"]
#         })
#
#
#
#     msg = (
#         f"🚚 Новый заказ доставки!\n\n"
#         f"🏠 Адрес: {address}\n"
#         f"📞 Телефон клиента: {phone}"
#         f"👤 Имя клиента: {name}"
#     )
#
#     send_telegram_notification(msg)
#
#     return templates.TemplateResponse("order_success.html", {
#         "request": request,
#         "name": name,
#         "address": address,
#         "phone": phone,
#         "price": price,
#         "cart": cart
#     })
#
#     request.session["cart"] = []
#
# def send_telegram_notification(message: str):
#     url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
#     payload = {
#         "chat_id": CHAT_ID,
#         "text": message
#     }
#     response = requests.post(url, data=payload)
#     return response.ok