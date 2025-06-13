from fastapi import APIRouter, Request, Form, Depends, HTTPException, Body
from fastapi.responses import HTMLResponse, JSONResponse, Response, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.models import Product, User, Order, OrderItem, TrackingEvent
from app.routes.dependencies import make_cart_key, update_product_popularity, get_current_user_optional, get_db
from app.routes.schemas import TrackingEventCreate
import matplotlib as plt
from collections import Counter
import plotly.express as px
import io
import pandas as pd
from io import BytesIO
import logging

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)



@router.post("/add-to-cart/{product_id}")
async def add_to_cart(request: Request, product_id: int, db: Session = Depends(get_db)):
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    name = product.name
    size = product.size
    color = product.color
    quantity = int(data.get("quantity", 1))

    print(f"Received size: {size!r}, color: {color!r}")
    logging.info(f"Incoming data: {data}")

    key = make_cart_key(product_id, name, size, color, quantity)

    cart = request.session.get("cart", {})
    if not isinstance(cart, dict):
        cart = {}

    if key in cart:
        cart[key]["quantity"] += quantity
    else:
        cart[key] = {
            "product_id": product.id,
            "name": name,
            "size": size or "default",
            "color": color or "default",
            "quantity": quantity
        }

    request.session["cart"] = cart
    logging.info(f"Cart after addition: {cart}")
    return JSONResponse(content={"cart": cart})


@router.get("/cart", response_class=HTMLResponse)
async def view_cart(
        request: Request,
        db: Session = Depends(get_db)):

    cart = request.session.get("cart", {})
    print("Full cart content:", cart)
    if not isinstance(cart, dict):
        cart = {}
    print("Current cart:", cart)

    cart_items = []
    grand_total = 0

    for key, item in cart.items():
        print(f"Key: {key}, Item: {item}")
        variant_id_str = key.split('_')[0]
        try:
            variant_id = int(variant_id_str)
        except (ValueError):
            continue

        product_variant = db.query(Product).filter(
            Product.id == variant_id
        ).first()


        if not product_variant:
            continue

        print("Ключи в корзине:", list(cart.keys()))
        print("ProductVariant fetched for adding to cart:", product_variant)

        name = product_variant.name
        size = product_variant.size
        color = product_variant.color
        price = product_variant.price
        quantity = item.get("quantity")
        if quantity is None:
            print(f"⚠️ Пропущен элемент без quantity: {item}")
            continue
        total_price = product_variant.price * quantity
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

    return templates.TemplateResponse("cart.html", {
        "request": request,
        "cart_items": cart_items,
        "grand_total": grand_total
    })


@router.post("/update_cart")
async def update_cart(request: Request):
    form_data = await request.form()
    cart = request.session.get("cart", {})
    print("Incoming form_data:", form_data)
    print("Cart before update:", cart)
    print("Cart keys:", list(cart.keys()))
    print(f"Form keys: {[key for key in form_data.keys()]}")

    for key, quantity_str in form_data.items():
        if key.startswith("quantities[") and key.endswith("]"):
            composite_key = key[len("quantities["):-1]
            print(f"Trying to update: {composite_key} with quantity {quantity_str}")

            try:
                quantity = int(quantity_str)
                if quantity < 1:
                    print(f"Removing {composite_key} from cart because quantity < 1")
                    if composite_key in cart:
                        cart.pop(composite_key)  # Удаляем товар из корзины
                else:
                    if composite_key in cart:
                        print(f"Updating {composite_key} quantity from {cart[composite_key]['quantity']} to {quantity}")
                        cart[composite_key]["quantity"] = quantity
                    else:
                        print(f"Key {composite_key} not found in cart")
            except ValueError:
                print(f"Invalid quantity value for {composite_key}: {quantity_str}")
                continue



    request.session["cart"] = cart
    return RedirectResponse(url="/cart", status_code=302)



@router.post("/clear-cart")
def clear_cart(request: Request):
    request.session["cart"] = {}
    return RedirectResponse(url="/cart", status_code=302)



@router.post("/checkout")
async def checkout(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_optional)):

    cart = request.session.get("cart", {})
    if not cart:
        return RedirectResponse(url="/cart", status_code=302)

    if not user:
        return RedirectResponse(url="/login", status_code=302)

    order = Order(user_id=user.id)
    db.add(order)
    db.commit()
    db.refresh(order)

    for key, item in cart.items():
        try:
            product_id_str, size, color = key.split("_", 2)
            product_id = int(product_id_str)
        except ValueError:
            continue  # пропускаем некорректные ключи

        order_item = OrderItem(
            order_id=order.id,
            product_id=product_id,
            quantity=item["quantity"],
            size=size if size != 'default' else None,
            color=color if color != 'default' else None,
        )
        db.add(order_item)
    db.commit()

    request.session["cart"] = {}
    return templates.TemplateResponse("checkout.html", {"request": request})



@router.get("/checkout-success", response_class=HTMLResponse)
def checkout_success(request: Request):
    return templates.TemplateResponse("checkout.html", {"request": request})


@router.post("/track")
async def track_event(
        event: TrackingEventCreate,
        request: Request,
        db: Session = Depends(get_db),

):
    raw = await request.body()
    logger.info(f"Raw request body: {raw}")

    body = await request.json()
    print(">>> RAW REQUEST:", body)

    if event.event_type == "purchase_complete":
        return RedirectResponse(url="/", status_code=303)

    client_ip = request.client.host
    tracking_entry = TrackingEvent(
        event_type=event.event_type,
        timestamp=event.timestamp,
        user_agent=event.user_agent or request.headers.get("user_agent"),
        client_ip=client_ip,
        data=event.data,
        page=event.page,
        time_spent=event.time_spent,
        product_id=event.product_id
    )
    db.add(tracking_entry)
    db.commit()
    db.refresh(tracking_entry)
    logger.info(f"Event tracked: {event.event_type} from IP: {client_ip}")
    return {"status": "ok", "id": tracking_entry.id}


@router.get("/analytics", response_class=HTMLResponse)
def analytics_page(request: Request, db: Session = Depends(get_db)):
    # --- Распределение событий ---
    event_types = db.query(TrackingEvent.event_type).all()
    event_counts = Counter([e[0] for e in event_types])
    df_events = pd.DataFrame(event_counts.items(), columns=["event", "count"])
    fig_event = px.bar(df_events, x="event", y="count", title="События по типам")
    event_chart = fig_event.to_html(full_html=False)

    # --- Время нахождения на странице ---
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
        "time_chart": time_chart
    })