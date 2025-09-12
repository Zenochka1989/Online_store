import pandas as pd
from pandas import json_normalize
from sqlalchemy import create_engine
from sqlalchemy import func
import plotly.express as px
import plotly.graph_objects as go
from deploying_with_container.app.routes.schemas import OrderStatusEnum
from deploying_with_container.app.db import SessionLocal, Base
from deploying_with_container.app.models import Product, User, Order, TrackingEvent, OrderStatusEnum, OrderItem, Subtype, ProductSubtype, Favorite
import json
from dash import dcc, html, Dash
from deploying_with_container.app.config import settings_env
import numpy as np
from deploying_with_container.app import models




# app = Dash(__name__)

dash_app = Dash(__name__, requests_pathname_prefix="/dashboard/")
app_dash = dash_app.server


SQLALCHEMY_DATABASE_URL = settings_env.DATABASE_URL
engine = create_engine(SQLALCHEMY_DATABASE_URL)
Base.metadata.create_all(bind=engine)
session = SessionLocal()


def get_sales_stats(session):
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
                 title='Sales of products',
                 labels={'product_name': 'Product', 'total_quantity': 'Number of units sold'})
    return fig


def get_users_with_carts(session):
    users_with_carts = (
        session.query(User)
        .join(Order, User.id == Order.user_id)
        .join(OrderItem, Order.id == OrderItem.order_id)
        .group_by(User.id)
        .having(func.count(OrderItem.id) > 0)
        .all()
    )
    return users_with_carts


def get_cart_stats(session):
    stats = (
        session.query(
            User.username,
            func.count(OrderItem.id).label("items_in_cart"),
            func.sum(Product.price * OrderItem.quantity).label("total_value")
        )
        .join(Order, User.id == Order.user_id)
        .join(OrderItem, Order.id == OrderItem.order_id)
        .join(Product, Product.id == OrderItem.product_id)
        .group_by(User.id)
        .all()
    )
    return stats



def get_users_with_confirmed_orders(session):
    users_with_orders = (
        session.query(User)
        .join(Order, User.id == Order.user_id)
        .filter(Order.status != OrderStatusEnum.cart.value)
        .distinct()
        .all()
    )
    return users_with_orders


def get_abandoned_carts(session):
    users_with_carts = get_users_with_carts(session)
    users_with_orders = get_users_with_confirmed_orders(session)

    abandoned_users = list(
    set([user.id for user in users_with_carts]) - set([user.id for user in users_with_orders])
    )

    return len(abandoned_users), len(users_with_carts)


def plot_abandoned_carts(abandoned_count, total_cart_users):
    confirmed_count = total_cart_users - abandoned_count

    if abandoned_count == 0 and confirmed_count == 0:
        print("No data to display the graph.")
        return None

    fig = go.Figure(go.Pie(
        labels=['Placed an order', 'They threw the cart'],
        values=[confirmed_count, abandoned_count],
        hole=0.4
    ))
    fig.update_layout(title_text='Statistics of abandoned cart')
    return fig


def get_cohort_dataframe(session):
    orders_df = pd.read_sql("""
        SELECT o.id AS order_id,
               o.user_id,
               o.created_at,
               oi.quantity,
               p.price
        FROM orders o
        JOIN order_items oi ON o.id = oi.order_id
        JOIN products p ON p.id = oi.product_id
    """, con=engine, parse_dates=['created_at'])

    orders_df['order_month'] = orders_df['created_at'].dt.to_period('M')
    orders_df['cohort_month'] = (orders_df.groupby('user_id')['created_at'].transform('min').dt.to_period('M'))

    def cohort_index(row):
        if pd.isna(row['order_month']) or pd.isna(row['cohort_month']):
            return np.nan
        return (row['order_month'].year * 12 + row['order_month'].month) - \
            (row['cohort_month'].year * 12 + row['cohort_month'].month) + 1

    orders_df['cohort_index'] = orders_df.apply(cohort_index, axis=1)
    orders_df['revenue'] = orders_df['quantity'] * orders_df['price']
    orders_df['revenue'] = pd.to_numeric(orders_df['revenue'], errors='coerce')

    orders_df['order_month'] = orders_df['order_month'].astype(str)
    orders_df['cohort_month'] = orders_df['cohort_month'].astype(str)

    return orders_df


def plot_monthly_revenue(orders_df):
    monthly_revenue = orders_df.groupby('order_month')['revenue'].sum().reset_index()

    fig = px.bar(
        monthly_revenue,
        x='order_month',
        y='revenue',
        title='Total revenue by months',
        labels={'order_month': 'Month', 'revenue': 'Revenue'},
        color='revenue',
        color_continuous_scale='Blues'
    )

    fig.update_layout(xaxis_tickangle=-45)

    return fig


def plot_cohort_heatmap(df):
    if df.empty:
        return px.imshow([[0]],
                         labels=dict(x="One month from registration", y="Cohort", color="Retention"),
                         title="Cohort analysis (no data)"), pd.DataFrame()

    cohort_data = (
        df.groupby(['cohort_month', 'cohort_index'])['user_id']
        .nunique()
        .reset_index()
    )
    cohort_pivot = cohort_data.pivot(index='cohort_month', columns='cohort_index', values='user_id')
    if cohort_pivot.empty:
        return px.imshow([[0]],
                         labels=dict(x="One month from registration", y="Cohort", color="Retention"),
                         title="Cohort analysis (no cohorts)"), pd.DataFrame()

    cohort_percent = cohort_pivot.divide(cohort_pivot.iloc[:, 0], axis=0)

    cohort_percent_str = cohort_percent.astype(str)

    fig = px.imshow(cohort_percent,
                    text_auto=True,
                    labels=dict(x="One month from the moment of registration", y="Cohort", color="Retention"),
                    title="Cohort analysis of user retention")
    return fig, cohort_percent_str


def plot_retention_curve(df):
    if df.empty:
        return None, pd.DataFrame()
    cohort_data = (
        df.groupby(['cohort_month', 'cohort_index'])['user_id']
        .nunique()
        .reset_index()
    )
    cohort_pivot = cohort_data.pivot_table(index='cohort_month', columns='cohort_index', values='user_id', aggfunc='nunique')
    if cohort_pivot.empty:
        print("There is no data to build a cohort analysis")
        return None, None
    retention = cohort_pivot.divide(cohort_pivot.iloc[:, 0:1], axis=0)
    retention_long = retention.reset_index().melt(id_vars='cohort_month', var_name='cohort_index', value_name='retention')

    retention_long['retention'] = retention_long['retention'].astype(str)

    fig = px.line(
        retention_long,
        x='cohort_index',
        y='retention',
        color='cohort_month',
        markers=True,
        title="Cohort retention graph",
        labels={'cohort_index': 'Month', 'retention': 'Retention'}
    )
    return fig, retention_long


def plot_ltv(df):
    ltv_data = (
        df.groupby(['cohort_month', 'cohort_index'])['revenue']
        .sum()
        .groupby(level=0).cumsum()
        .reset_index()
    )

    ltv_data['revenue'] = ltv_data['revenue'].astype(str)
    fig = px.line(
        ltv_data,
        x='cohort_index',
        y='revenue',
        color='cohort_month',
        markers=True,
        title='LTV by cohorts',
        labels={'cohort_index': 'Month', 'revenue': 'LTV'}
    )
    return fig, ltv_data




def safe_parse_data(x):
    if not x:
        return {}
    if isinstance(x, dict):
        return x
    try:
        return json.loads(x)
    except (json.JSONDecodeError, TypeError):
        return {}


def infer_event_type(row):
    page = row['page']
    if page == '/cart':
        return 'add_to_cart'
    elif page == '/success':
        return 'payment'
    elif isinstance(page, str) and page.startswith('/product/'):
        return 'product_view'
    elif page == '/favorites':
        return 'favorite'
    else:
        return 'unknown'


def load_data():
    df = pd.read_sql("SELECT * FROM tracking_events", con=engine)
    print("source data:")
    print(df.head())
    print(f"Data: {df['data'].head(10)}")

    df["data"] = df["data"].apply(safe_parse_data)
    df_data_expanded = pd.json_normalize(df["data"])

    df = df.join(df_data_expanded, rsuffix='_json')

    df['received_at'] = pd.to_datetime(df['received_at'], utc=True, errors="coerce")
    # df["geo"] = df["data"].apply(lambda x: x.get("geo") if x else {})
    if "geo" in df_data_expanded.columns:
        geo_expanded = df_data_expanded["geo"].dropna().apply(pd.Series)
        geo_expanded = geo_expanded.add_prefix("geo.")
        df = df.join(geo_expanded)

    df["ip"] = df.get("geo.ip", None)
    df["country"] = df.get("geo.country_name", None)
    df["region"] = df.get("geo.region", None)
    df["time_spent"] = df_data_expanded.get("time_spent")
    df["page"] = df_data_expanded.get("page")
    df["user_agent"] = df_data_expanded.get("user_agent")
    df['event_type'] = df.apply(infer_event_type, axis=1)
    # df["ip"] = df_data_expanded["geo.ip"]
    # df["country"] = df_data_expanded["geo.country_name"]
    # df["region"] = df_data_expanded["geo.region"]
    # df["time_spent"] = df_data_expanded.get("time_spent")
    # df["page"] = df_data_expanded.get("page")
    # df["user_agent"] = df_data_expanded.get("user_agent")
    # df['event_type'] = df.apply(infer_event_type, axis=1)

    print("Data after full expansion JSON:")
    print(f"DF: {df.head()}")

    return df

df = load_data()
print(f"DF: {df['event_type'].head()}")
print(df['page'].value_counts(dropna=False))





fig1 = px.histogram(df, x="received_at", title="Schedule of visits by time", marginal="box", hover_data=df)

country_counts = df["country"].value_counts().reset_index()
country_counts.columns = ["country", "count"]
fig2 = px.choropleth(
    country_counts,
    locations="country",
    locationmode="country names",
    color="count",
    color_continuous_scale="Viridis",
    title="Geography of visits"
)

click_types = ['add_to_cart', 'product_view', 'payment']
filtered_df = df[df["event_type"].isin(click_types)]
click_counts = (
    filtered_df
    .groupby(["event_type", pd.Grouper(key="received_at", freq="D")])
    .size()
    .reset_index(name="count")
)



print(df["received_at"].dtype)
print(filtered_df.shape)
print(filtered_df["received_at"].isna().sum())

fig3 = px.bar(
    click_counts,
    x="received_at",
    y="count",
    color="event_type",
    title="Clicks on pages 'Payment' by days"
)



filtered_df_page = df[df["page"].isin(["/catalog", "/cart", "/login", "/register", "/contact", "/checkout", "/favorites", "/forgot_password", "/home", "/profile", "/product_detail", "/success"])]
fig4 = px.histogram(
    filtered_df_page,
    x="page",
    color="page",
    title="Distribution of clicks by pages",
    labels={"page": "Page", "count": "Number of clicks"},
)


def calculate_conversion(df):
    users_with_visit = df[df["event_type"] == "product_view"]["user_agent"].unique()
    users_with_payment = df[df["event_type"] == "payment"]["user_agent"].unique()

    visits = set(users_with_visit)
    payments = set(users_with_payment)

    converted = visits & payments
    conversion_rate = len(converted) / len(visits) * 100 if visits else 0

    return round(conversion_rate, 2), len(converted), len(visits)

conversion_rate, n_converted, n_visits = calculate_conversion(df)

conversion_text = html.Div([
    html.H3("Conversion of visits and payment"),
    html.P(f"Total visitors: {n_visits}"),
    html.P(f"Made a payment: {n_converted}"),
    html.P(f"Conversion: {conversion_rate}%")
])


def get_cart_items(session):
    carts = session.query(OrderItem).join(Order).filter(Order.status==OrderStatusEnum.cart.value).all()
    df_cart = pd.DataFrame([{
        "product_name": item.product.name,
        "quantity": item.quantity
    } for item in carts])
    return df_cart

df_cart = get_cart_items(session)
if not df_cart.empty:
    fig_cart = px.bar(df_cart, x="product_name", y="quantity", title="Products currently in carts")
else:
    fig_cart = px.bar(
        pd.DataFrame({'product_name': ['No products'], 'quantity': [0]}),
        x='product_name', y='quantity',
        title='Products currently in carts (empty)'
    )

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
    title="Most purchased products",
    labels={"product_name": "Product", "quantity": "Quantity sold"}
)


abandoned_users, users_with_carts = get_abandoned_carts(session)
if users_with_carts > 0:
    fig_abandoned = plot_abandoned_carts(abandoned_users, users_with_carts)
else:
    print("There are no users with carts.")
    fig_abandoned = px.imshow([[0]],
                              labels=dict(x=0.5, y=0.5, showarrow=False, font=dict(size=16)),
                              title="No abandoned carts data")

print(f"Abandoned count: {abandoned_users}")
print(f"Total cart users: {users_with_carts}")


sales_df = get_sales_stats(session)
fig_sales = plot_sales_bar(sales_df)

df_cohort = get_cohort_dataframe(session)
print(f"Cohort_df: {df_cohort}")

fig_cohort, cohort_percent_str = plot_cohort_heatmap(df_cohort)
fig_retention, retention_str = plot_retention_curve(df_cohort)
fig_ltv, ltv_str = plot_ltv(df_cohort)
fig_monthly_revenue = plot_monthly_revenue(df_cohort)
print(f"LTV: {ltv_str.head()}")




# Layout Dash
dash_app.layout = html.Div([
    html.H1("User behavior analytics"),
    dcc.Graph(figure=fig1),
    dcc.Graph(figure=fig2),
    dcc.Graph(figure=fig3),
    dcc.Graph(figure=fig4),
    dcc.Graph(figure=fig_orders),
    dcc.Graph(figure=fig_cart),
    dcc.Graph(figure=fig_monthly_revenue),
    dcc.Graph(figure=fig_ltv),
    dcc.Graph(figure=fig_cohort),
    dcc.Graph(figure=fig_retention),
    dcc.Graph(figure=fig_abandoned),
    dcc.Graph(figure=fig_sales),
    dcc.Location(id='url', refresh=False),
    html.Div(id='graph-container'),
    conversion_text,
])


# app.layout = html.Div([
#     html.H1("User behavior analytics"),
#     dcc.Graph(figure=fig1),
#     dcc.Graph(figure=fig2),
#     dcc.Graph(figure=fig3),
#     dcc.Graph(figure=fig4),
#     dcc.Graph(figure=fig_popular),
#     dcc.Graph(figure=fig_orders),
#     dcc.Graph(figure=fig_cart),
#     dcc.Graph(figure=fig_ltv),
#     dcc.Graph(figure=fig_cohort),
#     dcc.Graph(figure=fig_retention),
#     dcc.Location(id='url', refresh=False),
#     html.Div(id='graph-container'),
#     conversion_text,
# ])



# if __name__ == '__main__':
#     app.run(debug=True)