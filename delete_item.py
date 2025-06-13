from app.db import SessionLocal
from app.models import Product

def delete_item(item: str):
    db = SessionLocal()
    item = db.query(Product).filter(Product.name == item).first()
    if item:
        db.delete(item)
        db.commit()
        print(f"Item '{item}' is deleted")
    else:
        print(f"Item '{item}' is not found")
    db.close()

if __name__ == "__main__":
    delete_item("car6")