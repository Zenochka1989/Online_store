import json
from fastapi import FastAPI, Query, UploadFile, File, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY
from deploying_with_container.app.routes import shop, admin_router
from deploying_with_container.app.db import SessionLocal
from deploying_with_container.app.routes.schemas import RegisterForm, ReviewResponse, StockItem, UpdateOrderStatus
from deploying_with_container.app.models import User, Product, Review, Order, ProductSubtype, Favorite, Customer, Subtype, TrackingEvent, OrderStatusEnum, OrderItem, OrderTracking
from deploying_with_container.app.routes.dependencies import get_db, get_current_user_optional, current_admin, load_settings, save_settings, get_translations, sync_subtypes_from_config, serialize_product
from deploying_with_container.app.security import verify_password, hash_password, create_reset_token, verify_reset_token, send_reset_email
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.wsgi import WSGIMiddleware
from deploying_with_container.app.dashboard import app_dash
from deploying_with_container.app.config import settings_env
from deploying_with_container.app.create_admin import create_admin_if_not_exists
from deploying_with_container.app.db import engine, Base
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from sqlalchemy.orm import joinedload
from PIL import Image
from pathlib import Path
from typing import List, Optional, Union
from uuid import uuid4
import stripe
from sqlalchemy.sql import or_
from dotenv import load_dotenv
import os
import bleach
from sqlalchemy import asc, desc
from pydantic import ValidationError
import logging
from urllib.parse import urlencode
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    config_path = Path(__file__).parent.parent / "app" / "settings" / "user_settings.json"
    sync_subtypes_from_config(db, config_path=str(config_path))
    db.close()

    yield


Base.metadata.create_all(bind=engine)
app = FastAPI(lifespan=lifespan)


security = HTTPBasic()
app.add_middleware(SessionMiddleware, secret_key=settings_env.SESSION_SECRET_KEY.get_secret_value())
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(shop.router)
app.include_router(admin_router.admin_router)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "static/uploads"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/dashboard", WSGIMiddleware(app_dash))
load_dotenv()
STRIPE_PUBLIC_KEY = settings_env.STRIPE_PUBLIC_KEY
STRIPE_SECRET_KEY = settings_env.STRIPE_SECRET_KEY
IMAGE_DIR = "deploying_with_container/app/static/images"
stripe.api_key = STRIPE_SECRET_KEY
MAX_SIZE = 300


create_admin_if_not_exists()

def get_product_subtypes(db):
    return [
        subtype.name
        for subtype in db.query(ProductSubtype).order_by(ProductSubtype.name).all()
    ]

def url_with_filters(request: Request, new_filters: dict):
    query_params = dict(request.query_params)
    query_params.update(new_filters)
    query_params = {k: v for k, v in query_params.items() if v}
    query_string = urlencode(query_params)
    return f"/catalog?{query_string}" if query_string else "/catalog"

templates.env.globals['url_with_filters'] = url_with_filters


async def save_and_resize(file: UploadFile, filename: str) -> str:
    os.makedirs(IMAGE_DIR, exist_ok=True)
    path = os.path.join(IMAGE_DIR, filename)

    contents = await file.read()
    with open(path, "wb") as buffer:
        buffer.write(contents)

    with Image.open(path) as img:
        width, height = img.size
        print(f"Original size: {width}x{height}")
        if width > MAX_SIZE or height > MAX_SIZE:
            scaling_factor = min(MAX_SIZE / width, MAX_SIZE / height)
            new_size = (int(width * scaling_factor), int(height * scaling_factor))
            print(f"Resizing to: {new_size}")
            if hasattr(Image, "Resampling"):
                RESAMPLE = Image.Resampling.LANCZOS
            else:
                RESAMPLE = Image.LANCZOS
            img = img.resize(new_size, RESAMPLE)
            img.save(path)
    return f"/static/images/{filename}"

@app.post("/update-settings")
async def update_settings(
        theme: str = Form(...),
        product_style: str = Form(...),
        primary_color: str = Form(...),
        header_color: str = Form(...),
        bottom_color: str = Form(...),
        font: str = Form(...),
        logo: UploadFile = File(None),
        banner_images: List[UploadFile] = File(None),
        fon_image: UploadFile = File(None),

        contact_email: str = Form(None),
        contact_phone: str = Form(None),
        contact_address: str = Form(None),
        company: str = Form(None),

        instagram_contact: str = Form(None),
        youtube_contact: str = Form(None),
        telegram_contact: str = Form(None),
        facebook_contact: str = Form(None),

        product_subtypes_raw: str = Form(""),
        language: str = Form(...),
        currency: str = Form(...),
        about_us: str = Form(...),
        request: Request = None
):

    settings = load_settings()
    settings["theme"] = theme
    settings["product_style"] = product_style
    settings["primary_color"] = primary_color
    settings["header_color"] = header_color
    settings["bottom_color"] = bottom_color
    settings["font"] = font

    if logo and logo.filename:
        os.makedirs(IMAGE_DIR, exist_ok=True)

        logo_path = os.path.join(IMAGE_DIR, logo.filename)
        with open(logo_path, "wb") as buffer:
            buffer.write(await logo.read())
        settings["logo"] = f"/static/images/{logo.filename}"
    print("banner_images:", banner_images)
    for b in banner_images or []:
        print("banner:", b.filename)
    new_banner_files = []

    if banner_images:
        os.makedirs(IMAGE_DIR, exist_ok=True)
        for banner in banner_images:
            if banner and banner.filename:
                ext = banner.filename.split('.')[-1]
                new_filename = f"{uuid4().hex[:8]}.{ext}"  # генерируем уникальное имя
                banner_path = os.path.join(IMAGE_DIR, new_filename)
                with open(banner_path, "wb") as buffer:
                    buffer.write(await banner.read())
                new_banner_files.append(new_filename)


    if fon_image and fon_image.filename:
        os.makedirs(IMAGE_DIR, exist_ok=True)
        settings["fon_image"] = await save_and_resize(fon_image, fon_image.filename)
    # else:
    #     settings["fon_image"] = []
    if new_banner_files:
        settings["banner_images"] = new_banner_files
    settings["contact_email"] = contact_email
    settings["contact_phone"] = contact_phone
    settings["contact_address"] = contact_address
    settings["company"] = company
    settings["instagram_contact"] = instagram_contact
    settings["youtube_contact"] = youtube_contact
    settings["telegram_contact"] = telegram_contact
    settings["facebook_contact"] = facebook_contact
    product_subtypes = [line.strip() for line in product_subtypes_raw.splitlines() if line.strip()]
    settings["product_subtypes"] = product_subtypes
    settings["language"] = language
    settings["currency"] = currency
    settings["about_us"] = about_us

    form = await request.form()
    delivery_zones = []
    idx = 0
    while f"zone_name_{idx}" in form:
        zone_name = form.get(f"zone_name_{idx}")
        zone_time = form.get(f"zone_time_{idx}")
        zone_cost = form.get(f"zone_cost_{idx}")
        if zone_name and zone_time and zone_cost:
            delivery_zones.append({
                "zone": zone_name,
                "time": zone_time,
                "cost": zone_cost
            })
        idx += 1

    settings["delivery_zones"] = delivery_zones

    promotions = settings.get("promotions", [])
    new_promotions = []
    idx = 0
    while f"promo_title_{idx}" in form:
        title = form.get(f"promo_title_{idx}")
        description = form.get(f"promo_description_{idx}")
        image_file = form.get(f"promo_image_{idx}")

        old_image = promotions[idx]["image"] if idx < len(promotions) else ""
        image_path = old_image
        if image_file and hasattr(image_file, "filename") and image_file.filename:
            os.makedirs(IMAGE_DIR, exist_ok=True)
            image_path = os.path.join(IMAGE_DIR, image_file.filename)
            with open(image_path, "wb") as f:
                f.write(await image_file.read())
            image_path = f"/static/images/{image_file.filename}"

        new_promotions.append({
                "title": title,
                "description": description,
                "image": image_path or ""
            })
        idx += 1

    settings["promotions"] = new_promotions

    save_settings(settings)
    return RedirectResponse("/", status_code=303)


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
    user: User = Depends(get_current_user_optional),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    sort: str = Query("", alias="sort"),
    stock: Optional[str] = Query(None),
    subtype: str = ""
):
    user_favorites = set()
    if user:
        fav_records = db.query(Favorite).filter(Favorite.user_id == user.id).all()
        user_favorites = {fav.product_id for fav in fav_records}

    query_set = db.query(Product).filter(Product.is_deleted == False)

    if subtype:
        query_set = query_set.join(Product.product_subtype).filter(ProductSubtype.name == subtype)

    selected_subtype = subtype

    product_subtypes_from_db = get_product_subtypes(db)

    if sort == "price_asc":
        query_set = query_set.order_by(asc(Product.price))
    elif sort == "price_desc":
        query_set = query_set.order_by(desc(Product.price))
    elif sort == "popularity_desc":
        query_set = query_set.order_by(desc(Product.popularity))
    else:
        query_set = query_set.order_by(Product.id)

    stock_int: Optional[int] = None
    if stock is not None:
        if stock == "":
            stock_int = None
        else:
            try:
                stock_int = int(stock)
            except ValueError:
                raise HTTPException(status_code=400, detail="stock It should be int")

    if stock_int is not None:
        query_set = query_set.filter(Product.stock >= stock)

    total = query_set.count()
    skip = (page - 1) * limit
    products = query_set.offset(skip).limit(limit).all()
    pages = (total + limit - 1) // limit

    reviews_data = {
        str(p.id): serialize_product(p)
        for p in products
    }

    for p in products:

        p.average_rating = (
            sum(r.rating for r in p.reviews) / len(p.reviews)
            if p.reviews else 0
        )


    logged_out = request.query_params.get("logged_out")
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("home.html", {
        "reviews_data_json": json.dumps(reviews_data, ensure_ascii=False),
        "request": request,
        "user": user,
        "username": user.username if user else None,
        "products": products,
        "logged_out": logged_out,
        "settings": settings,
        "page": page,
        "pages": pages,
        "user_favorites": user_favorites,
        "translations": translations,
        "sort": sort,
        "stock": stock,
        "selected_subtype": selected_subtype,
        "product_subtypes": product_subtypes_from_db
    })


@app.post("/", response_model=ReviewResponse)
async def create_review(
        rating: int = Form(...),
        comment: str = Form(...),
        product_id: int = Form(...),
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional),
        media: UploadFile | None = File(None)
):
    media_path = None
    if media is not None:
        contents = await media.read()
        filename = f"{product_id}_{media.filename}"
        save_path = os.path.join(STATIC_DIR, "review_uploads", filename)
        with open(save_path, "wb") as f:
            f.write(contents)
        media_path = f"review_uploads/{filename}"


    db_review = Review(
        product_id=product_id,
        user_id=user.id,
        rating=rating,
        comment=comment,
        media_path=media_path
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review




@app.get("/admin/add-product")
def form_add_product(request: Request, db: Session = Depends(get_db), user: User = Depends(current_admin)):
    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)

    json_subtypes = settings.get("product_subtypes", [])

    existing_subtypes = db.query(ProductSubtype.name).all()
    existing_names = {s.name for s in existing_subtypes}

    for name in json_subtypes:
        if name not in existing_names:
            new_subtype = ProductSubtype(name=name)
            db.add(new_subtype)

    db.commit()

    subtypes = db.query(ProductSubtype).all()

    return templates.TemplateResponse("add_product.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "subtypes": subtypes,
        "translations": translations
    })


ALLOWED_TAGS = [
    'p', 'br', 'strong', 'b', 'em', 'i', 'u',
    'ul', 'ol', 'li',
    'a', 'img',
    'table', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td',
    'span', 'div'
]
ALLOWED_ATTRIBUTES = {
    '*': ['style'],
    'a': ['href', 'title', 'target'],
    'img': ['src', 'alt', 'title'],
    'table': ['style'],
    'th': ['style'],
    'td': ['style']
}


def clean_html(html: str) -> str:

    cleaner = bleach.Cleaner(
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True
    )

    cleaned = cleaner.clean(html)
    return cleaned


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
    subtype_id: Optional[str] = Form(None),
    popularity: int = Form(0)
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
        Product.size == size,
    ).first()

    if existing_product:
        raise HTTPException(status_code=400, detail="This product already exists in the catalog.")

    subtype_id_int = int(subtype_id) if subtype_id and subtype_id.strip() != "" else None
    subtype = None
    if subtype_id_int is not None:
        subtype = db.query(ProductSubtype).filter_by(id=subtype_id_int).first()
        if not subtype:
            raise HTTPException(status_code=404, detail="Subtype not found.")

    safe_description = clean_html(description)

    new_product = Product(
        name=name,
        description=safe_description,
        price=price,
        image_urls=image_urls,
        size=size,
        color=color,
        stock=stock,
        product_subtype_id=subtype.id if subtype else None,
        product_subtype=subtype if subtype else None,
        is_deleted=False,
        popularity=0
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    return RedirectResponse(url="/", status_code=303)



@app.get("/admin/update-stock")
def update_stock_form(request: Request, user: User = Depends(current_admin)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    return templates.TemplateResponse("update_stock.html", {
        "request": request,
        "user": user,
        "settings": settings,
        "translations": translations
    })

@app.post("/admin/update-stock")
async def update_stock_post(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_admin)
):
    form = await request.form()
    products = []

    for key in form.keys():
        if key.startswith("products["):
            index = key.split("[")[1].split("]")[0]
            field = key.split("][")[1].split("]")[0]

            while len(products) <= int(index):
                products.append({})
            products[int(index)][field] = int(form[key])

    updated_ids = []
    for item in products:
        product = db.query(Product).filter(Product.id == item["id"]).first()
        if product:
            product.stock = item["stock"]
            updated_ids.append(product.id)

    db.commit()

    return RedirectResponse(url="/admin/update-stock", status_code=303)


@app.get("/catalog", response_class=HTMLResponse)
def catalog_view(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_optional),
    q: str = Query("", alias="search"),
    color: str = Query("", alias="color"),
    size: str = Query("", alias="size"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    sort: str = Query("", alias="sort"),
    price_min: Optional[str] = Query(None),
    price_max: Optional[str] = Query(None),
    stock: Optional[str] = Query(None),
    search: str = "",
    subtype: str = "",
    reviews: str = ""
):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    skip = (page - 1) * limit
    query_set = db.query(Product)

    user_favorites = set()
    if user:
        user_favorites = {f.product_id for f in user.favorites}

    if subtype:
        query_set = query_set.join(Product.product_subtype).filter(ProductSubtype.name == subtype)

    selected_subtype = subtype

    product_subtypes_from_db = get_product_subtypes(db)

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

    query_set = query_set.options(joinedload(Product.reviews))
    query_set = query_set.filter(Product.is_deleted == False)

    def parse_price(value: Optional[str]) -> Optional[float]:
        if value is None or value.strip() == "":
            return None
        try:
            return float(value)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Incorrect number: {value}")

    price_min_f = parse_price(price_min)
    price_max_f = parse_price(price_max)

    if price_min_f is not None:
        query_set = query_set.filter(Product.price >= price_min_f)
    if price_max_f is not None:
        query_set = query_set.filter(Product.price <= price_max_f)

    if sort == "price_asc":
        query_set = query_set.order_by(asc(Product.price))
    elif sort == "price_desc":
        query_set = query_set.order_by(desc(Product.price))
    elif sort == "popularity_desc":
        query_set = query_set.order_by(desc(Product.popularity))
    else:
        query_set = query_set.order_by(Product.id)

    base_query = query_set
    all_variants = base_query.all()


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
                raise HTTPException(status_code=400, detail="stock It should be int")

    if stock_int is not None:
        query_set = query_set.filter(Product.stock >= stock)

    all_sizes = sorted(set(v.size for v in all_variants if v.size))
    all_colors = sorted(set(v.color for v in all_variants if v.color))

    total = query_set.count()
    products = query_set.offset(skip).limit(limit).all()
    pages = (total + limit - 1) // limit

    reviews_data = {
        str(p.id): serialize_product(p)
        for p in products
    }

    for p in products:
        p.average_rating = (
            sum(r.rating for r in p.reviews) / len(p.reviews)
            if p.reviews else 0
        )

    return templates.TemplateResponse("catalog.html", {
            "reviews_data_json": json.dumps(reviews_data, ensure_ascii=False),
            "request": request,
            "products": products,
            "user": user,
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
            "stock": stock,
            "reviews": reviews,
            "settings": settings,
            "selected_subtype": selected_subtype,
            "user_favorites": user_favorites,
            "translations": translations,
            "product_subtypes": product_subtypes_from_db
        })


@app.post("/catalog", response_model=ReviewResponse)
async def create_review(
        rating: int = Form(...),
        comment: str = Form(...),
        product_id: int = Form(...),
        db: Session = Depends(get_db),
        user=Depends(get_current_user_optional),
        media: UploadFile | None = File(None)
):
    media_path = None
    if media is not None:
        contents = await media.read()
        filename = f"{product_id}_{media.filename}"
        save_path = os.path.join(STATIC_DIR, "review_uploads", filename)
        with open(save_path, "wb") as f:
            f.write(contents)
        media_path = f"review_uploads/{filename}"

    db_review = Review(
        product_id=product_id,
        user_id=user.id,
        rating=rating,
        comment=comment,
        media_path=media_path
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review




@app.get("/api/products")
async def get_products(
    db: Session = Depends(get_db),
    q: str = Query("", alias="search"),
    skip: int = 0,
    limit: int = Query(10, ge=1),
    user: User = Depends(get_current_user_optional)
):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    query = db.query(Product)
    if q:
        query = query.filter(or_(Product.name.contains(q), Product.description.contains(q)))
    products = query.offset(skip).limit(limit).all()
    total = query.count()
    return {
            "products": products,
            "total": total,
            "user": user,
            "settings": settings,
            "translations": translations
           }


@app.get("/profile")
def set_profile(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    promotions = settings.get("promotions", [])
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("profile.html", {
        "request": request,
        "settings": settings,
        "promotions": promotions,
        "user": user,
        "translations": translations
    })


@app.get("/logout")
def logout(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    request.session.clear()
    return templates.TemplateResponse("login.html", {
        "request": request,
        "user": user,
        "settings": settings,
        "translations": translations
    })

@app.get("/login", response_class=HTMLResponse)
async def login_get(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("login.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })

@app.post("/login")
async def login_post(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=303)


@app.get("/forgot_password", response_class=HTMLResponse)
async def forgot_password_get(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("forgot_password.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })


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

        send_reset_email(email, reset_link)

    return RedirectResponse(url="/forgot_password", status_code=303)


@app.get("/reset-password", response_class=HTMLResponse)
async def reset_password_get(request: Request, token: str, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("reset_password.html", {
        "request": request,
        "token": token,
        "settings": settings,
        "user": user,
        "translations": translations
    })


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
async def get_register(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("register.html", {
        "request": request,
        "errors": None,
        "settings": settings,
        "user": user,
        "translations": translations
    })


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
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    user = db.query(User).filter(User.username == username).first()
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
            errors = {"username": "Name or email is already in use"}
            return templates.TemplateResponse("register.html", {
                "request": request,
                "errors": errors,
                "form_data": form.dict(),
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
            },
            "settings": settings,
            "user": user,
            "translations": translations
        })


@app.post("/create-payment-intent")
async def create_payment_intent(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    order_id = data.get("order_id")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return JSONResponse(status_code=404, content={"error": "The order not found"})


    total_amount = 0
    for item in order.items:
        total_amount += item.product.price * item.quantity

    total_amount_cents = int(total_amount * 100)

    settings = load_settings()
    currency = settings.get("currency", "usd")

    try:
        intent = stripe.PaymentIntent.create(
            amount=total_amount_cents,
            currency=currency,
            payment_method_types=["card"],
            metadata={"order_id": str(order.id)}
        )
        return {"client_secret": intent.client_secret}

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/stripe-webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    endpoint_secret = "YOUR_STRIPE_WEBHOOK_SECRET"

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        await handle_successful_payment(payment_intent, db)

    return {"status": "success"}


async def handle_successful_payment(payment_intent, db: Session):
    order_id = payment_intent.get("metadata", {}).get("order_id")
    if not order_id:
        return

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        return

    order.status = OrderStatusEnum.paid.value

    tracking = OrderTracking(
        order_id=order.id,
        status=OrderStatusEnum.paid.value,
        comment="Payment received successfully"
    )
    db.add(tracking)
    db.commit()


@app.get("/my-orders", response_class=HTMLResponse)
async def my_orders(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_optional)):
    if not user:
        return RedirectResponse(url="/login")

    orders = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).all()

    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse(
        "my_orders.html",
        {"request": request,
         "orders": orders,
         "settings": settings,
         "translations": translations,
         "user": user
         }
    )

@app.get("/order/{order_id}", response_class=HTMLResponse)
async def order_detail(order_id: int, request: Request, db: Session = Depends(get_db), user:User = Depends(get_current_user_optional)):
    order = db.query(Order).filter(Order.id == order_id).first()
    tracking = db.query(OrderTracking).filter(OrderTracking.order_id == order_id).all()
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse(
        "order_detail.html",
        {"request": request,
         "order": order,
         "tracking": tracking,
         "user": user,
         "settings": settings,
         "translations": translations
         }
    )


@app.post("/admin/orders/{order_id}/update-status")
async def update_order_status(
    request: Request,
    order_id: int,
    status_data: UpdateOrderStatus,
    user: User = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    data = await request.json()
    status = data.get("status")
    comment = data.get("comment", "")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = status_data.status
    db.add(order)

    tracking = OrderTracking(
        order_id=order.id,
        status=status,
        comment=comment
    )
    db.add(tracking)
    db.commit()

    return JSONResponse(content={"message": f"Статус заказа №{order.id} обновлён на '{status}'"})

@app.get("/admin/orders/{order_id}/update-status", response_class=HTMLResponse)
async def get_update_order_status(order_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user_optional)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    return templates.TemplateResponse("admin_order_status.html", {
        "request": request,
        "order": order,
        "user": user,
        "settings": settings,
        "translations": translations
    })


@app.get("/admin/orders", response_class=HTMLResponse)
async def admin_orders(request: Request, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user_optional)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")

    orders = db.query(Order).all()
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    return templates.TemplateResponse("admin_order.html", {
        "request": request,
        "orders": orders,
        "user": user,
        "settings": settings,
        "translations": translations
    })

@app.get("/contact", response_class=HTMLResponse)
def get_contact(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("contact.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })


@app.get("/payment-methods", response_class=HTMLResponse)
async def payment_methods(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("payment_methods.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })

@app.get("/terms-of-sale", response_class=HTMLResponse)
async def terms_of_sale(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("terms_of_sale.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })

@app.get("/return-policy", response_class=HTMLResponse)
async def return_policy(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("return_policy.html", {
        "request": request,
        "settings": settings,
        "user": user,
        "translations": translations
    })
