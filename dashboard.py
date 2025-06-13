import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy import func
from collections import Counter
import plotly.express as px
import plotly.graph_objects as go
from app.models import TrackingEvent, Product, OrderItem, Order
from app.db import SessionLocal
import dash
import json
import ast
from dash import dcc, html, Dash
from urllib.parse import urlparse, parse_qs
import os
import sqlite3

# Инициализация Dash
dash_app = Dash(__name__, requests_pathname_prefix="/dashboard/")
app_dash = dash_app.server

SQLALCHEMY_DATABASE_URL = "sqlite:///./app/shop.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
session = SessionLocal()


def get_sales_stats(session):
    # Получаем сумму проданных товаров по продуктам
    product_counts = (
        session.query(Product.name, func.sum(OrderItem.quantity).label('total_quantity'))
        .join(OrderItem, Product.id == OrderItem.product_id)
        .group_by(Product.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .all()
    )
    df_sales = pd.DataFrame(product_counts, columns=['product_name', 'total_quantity'])
    return df_sales

def plot_sales_bar(df_sales):
    fig = px.bar(df_sales, x='product_name', y='total_quantity',
                 title='Продажи товаров',
                 labels={'product_name': 'Товар', 'total_quantity': 'Количество проданных единиц'})
    return fig

def get_cart_events(session):
    # Получаем всех пользователей, которые добавляли товары в корзину
    add_cart_events = session.query(TrackingEvent).filter(
        TrackingEvent.event_type == 'add_to_cart'
    ).all()

    users_with_cart = set()
    for event in add_cart_events:
        # Предполагается, что user_id можно получить из event.data, если нет — можно по client_ip, user_agent
        user_id = event.data.get('user_id')  # если есть, иначе пропустить
        if user_id:
            users_with_cart.add(user_id)

    return users_with_cart

def get_users_with_orders(session):
    # Получаем пользователей, которые оформили хотя бы один заказ
    users_with_orders = set(
        user_id for (user_id,) in session.query(Order.user_id).distinct()
    )
    return users_with_orders

def get_abandoned_carts(session):
    users_with_cart = get_cart_events(session)
    users_with_orders = get_users_with_orders(session)

    abandoned_users = users_with_cart - users_with_orders
    return len(abandoned_users), len(users_with_cart)


def plot_abandoned_carts(abandoned_count, total_cart_users):
    fig = go.Figure(go.Pie(
        labels=['Оформили заказ', 'Бросили корзину'],
        values=[total_cart_users - abandoned_count, abandoned_count],
        hole=0.4
    ))
    fig.update_layout(title_text='Статистика брошенных корзин')
    return fig

def safe_parse_data(x):
    if isinstance(x, dict):
        return x
    elif isinstance(x, str):
        try:
            return ast.literal_eval(x)
        except (ValueError, SyntaxError):
            return None
    return None
def load_data():
    df = pd.read_sql("SELECT * FROM tracking_events", con=engine)

    df["data"] = df["data"].apply(safe_parse_data)
    print(df["data"].iloc[0])

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["geo"] = df["data"].apply(lambda x: x.get("geo") if x else None)
    df["country"] = df["geo"].apply(lambda x: x.get("country_name") if x else None)
    df["region"] = df["geo"].apply(lambda x: x.get("region") if x else None)
    df["time_spent"] = df["data"].apply(lambda x: x.get("time_spent") if x else None)
    df["event_type"] = df["data"].apply(lambda x: x.get("event_type") if x else None)
    df["page"] = df["data"].apply(lambda x: x.get("page") if x else None)

    return df

# Загрузка данных
df = load_data()

time_df = df[["user_agent", "time_spent"]].dropna()
user_time = time_df.groupby("user_agent").sum().reset_index()

fig_time = px.histogram(
    user_time,
    x="time_spent",
    nbins=30,
    marginal="box",
    title="Распределение времени, проведенного на сайте (в секундах)"
)

# График по времени посещений
fig1 = px.histogram(df, x="timestamp", title="График посещений по времени", marginal="box", hover_data=df)

# График географии
country_counts = df["country"].value_counts().reset_index()
country_counts.columns = ["country", "count"]
fig2 = px.choropleth(
    country_counts,
    locations="country",
    locationmode="country names",
    color="count",
    color_continuous_scale="Viridis",
    title="География посещений"
)

# Анализ кликов на страницы "download" и "payment"
filtered_df = df[df["event_type"] == "click"]
click_counts = (
    filtered_df[filtered_df["page"].isin(["Каталог", "Корзина", "Оформить заказ", "Оплатить"])]
    .groupby(["page", pd.Grouper(key="timestamp", freq="D")])
    .size()
    .reset_index(name="count")
)



fig3 = px.line(
    click_counts,
    x="timestamp",
    y="count",
    color="page",
    title="Клики по страницам 'Оплата' по дням"
)


fig4 = px.histogram(
    filtered_df[filtered_df["page"].isin(["Каталог", "Корзина", "Оформить заказ", "Оплатить"])],
    x="page",
    color="page",
    title="Распределение кликов по страницам",
    labels={"page": "Страница", "count": "Количество кликов"},
)

add_cart_events = session.query(TrackingEvent).filter(
    TrackingEvent.event_type == "add_to_cart"
).all()

product_ids = [
    str(event.data.get("product_id"))
    for event in add_cart_events
    if isinstance(event.data, dict) and event.data.get("product_id") is not None
]

product_counter = Counter(product_ids)

# Можно заменить product_id на имя, если есть
id_to_name = {str(p.id): p.name for p in session.query(Product).all()}

if product_counter:
    df_products = pd.DataFrame([
        {
            "product_id": pid,
            "product_name": id_to_name.get(pid, f"Товар {pid}"),
            "count": count
        }
        for pid, count in product_counter.items()
    ])

    print(df_products.columns)
    print(df_products.head())

    fig_popular = px.bar(
        df_products.sort_values("count", ascending=False),
        x="product_name",
        y="count",
        title="Самые популярные товары",
        labels={"product_name": "Товар", "count": "Количество добавлений в корзину"}
    )
else:
    df_products = pd.DataFrame(columns=["product_id", "product_name", "count"])
    fig_popular = px.bar(
        title="Нет данных о добавлениях в корзину",
    )
def calculate_conversion(df):
    users_with_visit = df[df["event_type"] == "visit"]["user_agent"].unique()
    users_with_payment = df[df["event_type"] == "payment"]["user_agent"].unique()

    visits = set(users_with_visit)
    payments = set(users_with_payment)

    converted = visits & payments
    conversion_rate = len(converted) / len(visits) * 100 if visits else 0

    return round(conversion_rate, 2), len(converted), len(visits)

conversion_rate, n_converted, n_visits = calculate_conversion(df)

conversion_text = html.Div([
    html.H3("Конверсия из визитов в оплату"),
    html.P(f"Всего посетителей: {n_visits}"),
    html.P(f"Совершили оплату: {n_converted}"),
    html.P(f"Конверсия: {conversion_rate}%")
])

product_counts = (
    session.query(Product.name, func.sum(OrderItem.quantity))
    .join(OrderItem, Product.id == OrderItem.product_id)
    .group_by(Product.name)
    .order_by(func.sum(OrderItem.quantity).desc())
    .all()
)

df = pd.DataFrame(product_counts, columns=["product_name", "quantity"])

fig_orders = px.bar(
    df,
    x="product_name",
    y="quantity",
    title="Наиболее покупаемые товары",
    labels={"product_name": "Товар", "quantity": "Кол-во продано"}
)



# Layout Dash
dash_app.layout = html.Div([
    html.H1("Аналитика посещений сайта"),
    dcc.Graph(figure=fig_time),
    dcc.Graph(figure=fig1),
    dcc.Graph(figure=fig2),
    dcc.Graph(figure=fig3),
    dcc.Graph(figure=fig4),
    dcc.Graph(figure=fig_popular),
    dcc.Graph(figure=fig_orders),

    dcc.Location(id='url', refresh=False),
    html.Div(id='graph-container'),
    conversion_text,
])

