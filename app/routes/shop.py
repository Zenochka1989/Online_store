from fastapi import APIRouter, Request, Form, Depends, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.models import Product, User, Review, Order, Subtype, OrderItem, TrackingEvent, OrderStatusEnum, Favorite
from app.routes.dependencies import make_cart_key, get_translations, update_product_popularity, get_current_user_optional, get_db, load_settings
from app.routes.schemas import TrackingEventCreate, OrderStatusUpdate, ReviewCreate, ReviewResponse
from collections import Counter
import plotly.express as px
import pandas as pd
import logging
import requests

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)
SETTINGS_FILE = "app/settings/user_settings.json"




@router.post("/add-to-cart/{product_id}")
async def add_to_cart(request: Request, product_id: int, db: Session = Depends(get_db)):
    try:
        data = await request.json()
    except Exception:
        form = await request.form()
        data = dict(form)

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    name = data.get("name") or product.name
    size = data.get("size") or "default"
    color = data.get("color") or "default"
    price = product.price
    quantity = int(data.get("quantity", 1))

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
    return JSONResponse(content={"cart": cart})


@router.get("/cart", response_class=HTMLResponse)
async def view_cart(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional),):

    cart = request.session.get("cart", {})
    logging.info(f"Cart loaded from session: {cart}")
    print("Full cart content:", cart)
    if not isinstance(cart, dict):
        cart = {}
    print("Current cart:", cart)
    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)

    cart_items = []
    grand_total = 0

    for key, item in cart.items():
        print(f"Key: {key}, Item: {item}")
        variant_id_str = key.split('_')[0]
        try:
            product_id = int(variant_id_str)
        except (ValueError):
            continue

        product_variant = db.query(Product).filter(
            Product.id == product_id
        ).first()


        if not product_variant:
            raise HTTPException(status_code=404, detail="Product not found")

        print("Keys in cart:", list(cart.keys()))
        print("ProductVariant fetched for adding to cart:", product_variant)

        name = item.get("name") if hasattr(product_variant, "name") else "unknown"
        size = product_variant.size
        color = product_variant.color
        price = product_variant.price

        print("Incoming cart:", cart)
        print(f"Using name={name!r}, size={size!r}, color={color!r}")

        print(f"Received size: {size!r}, color: {color!r}")


        quantity = item.get("quantity")
        if quantity is None:
            print(f"⚠️ Missed element without quantity: {item}")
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
    print(f"Cart_items: {cart_items}")
    return templates.TemplateResponse("cart.html", {
        "request": request,
        "cart_items": cart_items,
        "grand_total": grand_total,
        "settings": settings,
        "translations": translations,
        "user": user
    }, headers={
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0"
    })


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
def clear_cart(request: Request):
    request.session["cart"] = {}
    return RedirectResponse(url="/cart", status_code=302, headers={"Location": "/cart"})


BOT_TOKEN = "7322787360:AAHw6ap5YMqN8aCQBXUZXhe0AkE_FXJnSgM"
CHAT_ID = "7872381406"


@router.post("/checkout")
async def checkout(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional),
        address: str = Form(...),
        phone: str = Form(...),
        name: str = Form(...)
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

    grand_total = request.session.get("grand_total", 0)
    settings = load_settings()
    language = settings.get("language", "ru")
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
    msg = (
        f"🚚 New delivery order!\n\n"
        f"🏠 Address: {address}\n"
        f"📞 Customer's phone number: {phone}"
        f"👤 Customer's name: {name}"
    )

    send_telegram_notification(msg)

    request.session["cart"] = {}
    return templates.TemplateResponse("checkout.html", {
        "request": request,
        "grand_total": grand_total,
        "settings": settings,
        "user": user,
        "translations": translations
    })

def send_telegram_notification(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    response = requests.post(url, data=payload)
    return response.ok


@router.get("/checkout-success", response_class=HTMLResponse)
def checkout_success(request: Request, user: User = Depends(get_current_user_optional)):
    settings = load_settings()
    language = settings.get("language", "ru")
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
    language = settings.get("language", "ru")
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
    language = settings.get("language", "ru")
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
    fig_event = px.bar(df_events, x="event", y="count", title="События по типам")
    event_chart = fig_event.to_html(full_html=False)
    settings = load_settings()
    language = settings.get("language", "ru")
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
    fig_time = px.histogram(df_time, x="time_spent", nbins=20, title="Время на странице (сек)")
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
def product_detail(request: Request, product_id: int, user: User = Depends(get_current_user_optional), db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        print("❌ Product not found in DB:", product_id)
        raise HTTPException(status_code=404, detail="Product not found")

    reviews = db.query(Review).filter(Review.product_id == product_id).all()

    user_favorites = set()
    if user:
        fav_records = db.query(Favorite).filter(Favorite.user_id == user.id).all()
        user_favorites = {fav.product_id for fav in fav_records}

    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)
    print("✅ Product found:", product.name)
    print("🔥 the route product_detail is loaded")
    return templates.TemplateResponse("product_detail.html", {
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
    favorites = db.query(Favorite).filter_by(user_id=user.id).all()
    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)
    return templates.TemplateResponse("favorites.html",
        {
            "request": request,
            "favorites": favorites,
            "settings": settings,
            "user": user,
            "translations": translations
        })


@router.post("/favorites/{product_id}")
def add_to_favorites(product_id: int, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):
    existing = db.query(Favorite).filter_by(user_id=user.id, product_id=product_id).first()
    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)
    if existing:
        raise HTTPException(status_code=400, detail="Already in favorites")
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
    fav = db.query(Favorite).filter_by(user_id=user.id, product_id=product_id).first()
    settings = load_settings()
    language = settings.get("language", "ru")
    translations = get_translations(language)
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

@router.get("/favorites")
def get_favorites(db: Session = Depends(get_db), user=Depends(get_current_user_optional)):
    favorites = db.query(Favorite).filter_by(user_id=user.id).all()
    products = [fav.product for fav in favorites]
    return products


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


# @router.post("/", response_model=ReviewResponse)
# def create_review(review: ReviewCreate, db: Session = Depends(get_db), user=Depends(get_current_user_optional)):
#     db_review = Review(
#         product_id=review.product_id,
#         user_id=user.id,
#         rating=review.rating,
#         comment=review.comment
#     )
#     db.add(db_review)
#     db.commit()
#     db.refresh(db_review)
#     return db_review
