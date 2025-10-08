import pandas as pd

from deploying_with_container.app.db import SessionLocal
from deploying_with_container.app.models import Product, OrderItem, TrackingEvent
from deploying_with_container.app.db import engine

db = SessionLocal()
df_products = pd.read_sql("SELECT * FROM products", con=engine)
print(df_products.head())

def delete_item(product_name: str):

    product = db.query(Product).filter(Product.name == product_name).first()

    if not product:
        print(f"Product with name '{product_name}' not found.")
        return

    deleted_items = db.query(OrderItem).filter(OrderItem.product_id == product.id).delete()
    print(f"Deleted {deleted_items} related records in order_items.")

    deleted_tracking = db.query(TrackingEvent).filter(TrackingEvent.product_id == product.id).delete()
    print(f"Deleted {deleted_tracking} related records in tracking_events.")

    db.delete(product)
    db.commit()
    print(f"Product '{product_name}' successfully deleted.")

if __name__ == "__main__":
    delete_item("Warm vegetable ratatouille")