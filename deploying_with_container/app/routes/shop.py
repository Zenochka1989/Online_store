from fastapi import APIRouter, Request, Form, Depends, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from deploying_with_container.app.config import settings_env
from deploying_with_container.app.models import Product, User, Review, Order, Subtype, OrderItem, TrackingEvent, OrderStatusEnum, Favorite, Customer
from deploying_with_container.app.routes.dependencies import make_cart_key, get_translations, update_product_popularity, get_current_user_optional, get_db, load_settings, serialize_product
from deploying_with_container.app.routes.schemas import TrackingEventCreate, OrderStatusUpdate, ReviewCreate, ReviewResponse
from urllib.parse import urlencode
from collections import Counter
import plotly.express as px
import pandas as pd
import logging
import json
import requests
from pathlib import Path

router = APIRouter()
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")
logger = logging.getLogger(__name__)
SETTINGS_FILE = BASE_DIR / "settings" / "user_settings.json"




@router.post("/add-to-cart/{product_id}")
async def add_to_cart(request: Request, product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user_optional)):
    try:
        data = await request.json()
    except Exception:
        form = await request.form()
        data = dict(form)

    if user is None:
        return JSONResponse(
            status_code=401,
            content={"error": "User not authenticated"}
        )
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    name = data.get("name") or product.name
    size = data.get("size") or "default"
    color = data.get("color") or "default"
    price = product.price
    quantity = int(data.get("quantity", 1))

    order = (
        db.query(Order)
        .filter(Order.user_id == user.id, Order.status == OrderStatusEnum.cart.value)
        .first()
    )
    if not order:
        order = Order(user_id=user.id, status=OrderStatusEnum.cart.value)
        db.add(order)
        db.commit()
        db.refresh(order)

    order_item = (
        db.query(OrderItem)
        .filter(
            OrderItem.order_id == order.id,
            OrderItem.product_id == product.id,
            OrderItem.size == size,
            OrderItem.color == color
        )
        .first()
    )

    if order_item:
        order_item.quantity += quantity
    else:
        order_item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            size=size,
            color=color,
        )
        db.add(order_item)

    db.commit()

    logging.info(f"Incoming data: {data}")

    key = make_cart_key(product_id, name, size, color)

    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        cart = {}

    if key in cart:
        cart[key]["quantity"] += quantity
    else:
        cart[key] = {
            "product_id": product.id,
            "name": name,
            "size": size,
            "color": color,
            "price": price,
            "quantity": quantity
        }

    request.session["cart"] = cart

    logging.info(f"Cart after addition: {cart}")
    return JSONResponse(content={"cart": cart, "order_id": order.id})


@router.get("/cart", response_class=HTMLResponse)
async def view_cart(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional),
):

    cart = request.session.get("cart", {})
    logging.info(f"Cart loaded from session: {cart}")

    if not isinstance(cart, dict):
        logging.warning("Cart in session is not a dict, resetting to empty dict")
        cart = {}

    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    cart_items = []
    grand_total = 0

    product_ids = []
    for key in cart.keys():
        try:
            product_id = int(key.split('_')[0])
            product_ids.append(product_id)
        except ValueError:
            logging.warning(f"Invalid cart key, cannot parse product_id: {key}")
            continue

    products = db.query(Product).filter(Product.id.in_(product_ids)).all()
    product_map = {product.id: product for product in products}

    for key, item in cart.items():
        try:
            product_id = int(key.split('_')[0])
        except ValueError:
            continue

        product_variant = product_map.get(product_id)
        if not product_variant:
            logging.warning(f"Product not found in DB for id {product_id}, skipping")
            continue

        name = getattr(product_variant, "name", "unknown")
        size = getattr(product_variant, "size", None)
        color = getattr(product_variant, "color", None)
        price = getattr(product_variant, "price", 0)

        quantity = item.get("quantity", 1)
        if not isinstance(quantity, int) or quantity <= 0:
            logging.warning(f"Invalid quantity for product {product_id}: {quantity}, skipping")
            continue

        total_price = price * quantity
        cart_items.append({
            "key": key,
            "product": product_variant,
            "quantity": quantity,
            "name": name,
            "size": size,
            "color": color,
            "price": price,
            "total_price": total_price
        })

        grand_total += total_price

    logging.info(f"Cart items prepared: {cart_items}")
    return templates.TemplateResponse(
        "cart.html",
        {
            "request": request,
            "cart_items": cart_items,
            "grand_total": grand_total,
            "settings": settings,
            "translations": translations,
            "user": user
        },
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )

@router.post("/update_cart")
async def update_cart(request: Request):
    form_data = await request.form()
    cart = request.session.get("cart", {})
    print("Received keys from form:", list(form_data.keys()))
    modified = False

    for key, quantity_str in form_data.items():
        if key.startswith("quantities[") and key.endswith("]"):
            composite_key = key[len("quantities["):-1]
            print("Received composite_key:", composite_key)
            print("Cart keys:", list(cart.keys()))
            print("Does composite_key match any cart key?", composite_key in cart)
            try:
                quantity = int(quantity_str)
                if quantity < 1:
                    print(f"Removing {composite_key} from cart because quantity < 1")
                    if composite_key in cart:
                        del cart[composite_key]
                        modified = True
                else:
                    if composite_key in cart and cart[composite_key]["quantity"] != quantity:
                        cart[composite_key]["quantity"] = quantity
                        modified = True
            except ValueError:
                    print(f"Invalid quantity value for {composite_key}: {quantity_str}")
                    continue

    if modified:
        request.session["cart"] = cart


    logging.info(f"Saving cart to session: {cart}")
    return RedirectResponse(url="/cart", status_code=302)




@router.post("/clear-cart")
async def clear_cart(request: Request):
    print("Cart before:", request.session.get("cart"))
    request.session["cart"] = {}
    print("Cart after:", request.session.get("cart"))
    return RedirectResponse(url="/cart", status_code=302)



BOT_TOKEN = settings_env.TELEGRAM_BOT_TOKEN
CHAT_ID = settings_env.TELEGRAM_CHAT_ID
print("BOT_TOKEN:", BOT_TOKEN)
print("CHAT_ID:", CHAT_ID)
@router.post("/checkout")
async def checkout(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional),
        address: str = Form(...),
        phone: str = Form(...),
        name: str = Form(...),
        email: str = Form(None),
        city: str = Form(...),
        comment: str = Form(None),

):

    cart = request.session.get("cart", {})
    if not cart:
        return RedirectResponse(url="/cart", status_code=302)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    order = Order(user_id=user.id)
    db.add(order)
    db.commit()
    db.refresh(order)

    grand_total = 0
    settings = load_settings()
    promotions = settings.get("promotions", [])
    language = settings.get("language", "en")
    translations = get_translations(language)
    for key, item in cart.items():
        try:
            product_id_str, size, color = key.split("_", 2)
            product_id = int(product_id_str)
        except ValueError:
            continue

        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            continue

        price = product.price
        item_total = price * item["quantity"]
        grand_total += item_total

        order_item = OrderItem(
            order_id=order.id,
            product_id=product_id,
            quantity=item["quantity"],
            size=size if size != 'default' else None,
            color=color if color != 'default' else None,
        )
        db.add(order_item)
    db.commit()
    request.session["grand_total"] = grand_total

    new_customer = Customer(
        name=name,
        phone=phone,
        email=email,
        address=address,
        city=city,
        comment=comment
    )
    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    items_text = "№  Product name       Quantity  Size  Color   Total amount\n"
    items_text += "-" * 60 + "\n"

    for idx, (key, item) in enumerate(cart.items(), 1):
        try:
            product_id_str, size, color = key.split("_", 2)
            product_id = int(product_id_str)
        except ValueError:
            continue

        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            continue

        price = product.price
        item_total = price * item["quantity"]

        name_str = (product.name[:25] + "..") if len(product.name) > 25 else product.name.ljust(25)
        qty_str = str(item["quantity"]).ljust(6)
        size_str = size.ljust(6) if size != 'default' else "-".ljust(6)
        color_str = color.ljust(6) if color != 'default' else "-".ljust(6)
        total_str = f"{item_total}"

        items_text += f"{str(idx).ljust(2)}  {name_str}  {qty_str}  {size_str}  {color_str}  {total_str}\n"

    msg = (
        f"🚚 New delivery order!\n\n"
        f"👤 Name: {name}\n"
        f"📞 Phone: {phone}\n"
        f"🏠 Address: {address}\n"
        f"🏙️ City: {city}\n"
        f"✉️ Email: {email or '-'}\n"
        f"💬 Comment: {comment or '-'}\n"
        f"🛒 Items:\n{items_text}"
        f"💰 Total amount: {grand_total}"
    )

    send_telegram_notification(msg)

    request.session["cart"] = {}
    return templates.TemplateResponse("checkout.html", {
        "request": request,
        "grand_total": grand_total,
        "settings": settings,
        "promotions": promotions,
        "user": user,
        "translations": translations,
        "customer_id": new_customer.id,
        "settings_env": settings_env
    })

def send_telegram_notification(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN.get_secret_value()}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    response = requests.post(url, data=payload)
    print("Telegram status:", response.status_code)
    print("Telegram response:", response.text)
    return response.ok


@router.get("/checkout-success", response_class=HTMLResponse)
def checkout_success(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("checkout.html", {
        "request": request,
        "user": user,
        "settings": settings,
        "translations": translations
    })


@router.put("/orders/{order_id}/confirm")
def confirm_order(order_id: int, user: User = Depends(get_current_user_optional), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status != "cart":
        raise HTTPException(status_code=400, detail="Order already confirmed or processed")

    order.status = OrderStatusEnum.confirmed.value
    db.commit()
    db.refresh(order)

    return {
        "message": "Order confirmed",
        "order_id": order.id,
        "new_status": order.status,
        "user": user,
        "settings": settings,
        "translations": translations
    }


@router.put("/orders/{order_id}/status")
def update_order_status(order_id: int, status_update: OrderStatusUpdate, user: User = Depends(get_current_user_optional), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = status_update.status.value
    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated",
        "order_id": order.id,
        "new_status": order.status,
        "user": user,
        "settings": settings,
        "translations": translations
    }


@router.post("/track")
async def track_event(
        request: Request,
        db: Session = Depends(get_db),

):
    body_bytes = await request.body()
    import json
    try:
        data = json.loads(body_bytes.decode('utf-8'))
    except Exception:
        return {"status": "error", "message": "Invalid JSON"}

    event = TrackingEventCreate(**data)
    print("✅ Parsed event:", event.dict())

    if event.event_type == "purchase_complete":
        return RedirectResponse(url="/", status_code=303)

    client_ip = request.client.host
    geo = event.data.get("geo") if event.data else None

    tracking_entry = TrackingEvent(
        event_type=event.event_type,
        timestamp=event.timestamp,
        user_agent=event.user_agent or request.headers.get("user_agent"),
        client_ip=client_ip,
        data=event.data,
        page=event.page,
        time_spent=event.time_spent,
        product_id=event.product_id,
        country=event.data.get("country_name") if geo else None,
        region=event.data.get("region") if geo else None,
        geo=geo
    )
    db.add(tracking_entry)
    db.commit()
    db.refresh(tracking_entry)
    logger.info(f"Event tracked: {event.event_type} from IP: {client_ip}")
    return {"status": "ok", "id": tracking_entry.id}


@router.get("/analytics", response_class=HTMLResponse)
def analytics_page(request: Request, user: User = Depends(get_current_user_optional), db: Session = Depends(get_db)):

    event_types = db.query(TrackingEvent.event_type).all()
    event_counts = Counter([e[0] for e in event_types])
    df_events = pd.DataFrame(event_counts.items(), columns=["event", "count"])
    fig_event = px.bar(df_events, x="event", y="count", title="Events by type")
    event_chart = fig_event.to_html(full_html=False)
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    page_unloads = db.query(TrackingEvent).filter(TrackingEvent.event_type == "page_unload").all()
    times = []
    for ev in page_unloads:
        if ev.data and "time_spent" in ev.data:
            try:
                times.append(float(ev.data["time_spent"]))
            except:
                continue

    df_time = pd.DataFrame(times, columns=["time_spent"])
    fig_time = px.histogram(df_time, x="time_spent", nbins=20, title="Time on the page (sec)")
    time_chart = fig_time.to_html(full_html=False)

    return templates.TemplateResponse("analytics.html", {
        "request": request,
        "event_chart": event_chart,
        "time_chart": time_chart,
        "settings": settings,
        "user": user,
        "translations": translations
    })

@router.get("/product/{product_id}")
def product_detail(
        request: Request,
        product_id: int,
        user: User = Depends(get_current_user_optional),
        db: Session = Depends(get_db),
        limit: int = Query(10, ge=1),
        page: int = Query(1, ge=1)
):
    skip = (page - 1) * limit
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        print("❌ Product not found in DB:", product_id)
        raise HTTPException(status_code=404, detail="Product not found")

    reviews = db.query(Review).filter(Review.product_id == product_id).all()
    if reviews is None:
        reviews = []

    user_favorites = set()
    if user:
        fav_records = db.query(Favorite).filter(Favorite.user_id == user.id).all()
        user_favorites = {fav.product_id for fav in fav_records}
    query_set = db.query(Product).filter(Product.is_deleted == False)
    products = query_set.offset(skip).limit(limit).all()
    reviews_data = {
        str(p.id): serialize_product(p)
        for p in products
    }

    for p in products:
        p.average_rating = (
            sum(r.rating for r in p.reviews) / len(p.reviews)
            if p.reviews else 0
        )
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    return templates.TemplateResponse("product_detail.html", {
        "reviews_data_json": json.dumps(reviews_data, ensure_ascii=False),
        "request": request,
        "product": product,
        "reviews": reviews,
        "settings": settings,
        "user": user,
        "user_favorites": user_favorites,
        "translations": translations
    })


@router.get("/favorites", response_class=HTMLResponse)
def favorites_html(request: Request, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):
    if not user:
        params = urlencode({"next": "/favorites", "message": "please_login"})
        return RedirectResponse(url=f"/login?{params}")

    favorites = db.query(Favorite).filter_by(user_id=user.id).all()
    settings = load_settings()
    promotions = settings.get("promotions", [])
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("favorites.html",
        {
            "request": request,
            "favorites": favorites,
            "settings": settings,
            "user": user,
            "translations": translations,
            "promotions": promotions
        }
                                      )

@router.get("/favorite/count")
async def favorite_count(request: Request, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):
    favorites = db.query(Favorite).filter_by(user_id=user.id).all()
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return JSONResponse({"count": len(favorites)})

@router.post("/favorites/{product_id}")
def add_to_favorites(product_id: int, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):

    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    existing = db.query(Favorite).filter_by(user_id=user.id, product_id=product_id).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Already in favorites"
        )
    fav = Favorite(user_id=user.id, product_id=product_id)
    db.add(fav)
    db.commit()
    return {
            "message": "Added to favorites",
            "settings": settings,
            "user": user,
            "translations": translations
           }

@router.delete("/favorites/{product_id}")
def remove_from_favorites(product_id: int, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):

    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)

    fav = db.query(Favorite).filter_by(user_id=user.id, product_id=product_id).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Not found in favorites")
    db.delete(fav)
    db.commit()
    return {
            "message": "Removed from favorites",
            "user": user,
            "settings": settings,
            "translations": translations
           }


@router.get("/api/subtypes")
def get_subtypes(category: str = Query(None), db: Session = Depends(get_db)):
    query = db.query(Subtype)
    if category:
        query = query.filter(Subtype.category == category)
    subtypes = query.all()
    return JSONResponse(content={"subtypes": [s.name for s in subtypes]})



@router.get("/cart/count")
async def cart_count(request: Request):
    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        cart = {}

    total_quantity = sum(item.get("quantity", 0) for item in cart.values())
    return {"count": total_quantity}

@router.get("/delivery", response_class=HTMLResponse)
async def delivery_info(request: Request, user=Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse(
        "delivery.html",
        {
            "request": request,
            "settings": settings,
            "translations": translations,
            "user": user
        }
    )


@router.get("/promotions")
async def show_promotions(request: Request, user=Depends(get_current_user_optional)):
    settings = load_settings()
    promotions = settings.get("promotions", [])
    language = settings.get("language", "en")
    translations = get_translations(language)
    return templates.TemplateResponse("promotions.html", {
        "request": request,
        "promotions": promotions,
        "settings": settings,
        "translations": translations,
        "user": user
    })

