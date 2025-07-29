from sqlalchemy.orm import Session
from app.models import OrderItem, Product, Order
from sqlalchemy import func
def update_product_popularity(db: Session) -> int:
    popularity_data = (
        db.query(OrderItem.product_id, func.sum(OrderItem.quantity).label("popularity"))
        .join(Order, OrderItem.order_id == Order.id)
        # .filter(Order.status != "cart")
        .group_by(OrderItem.product_id)
        .all()
    )



    updated_count = 0
    for product_id, popularity in popularity_data:
        print(f"Обновляется продукт {product_id}: популярность = {popularity}")
        updated = db.query(Product).filter_by(id=product_id).update(
            {Product.popularity: popularity}
        )
        updated_count += updated

    db.commit()
    return updated_count