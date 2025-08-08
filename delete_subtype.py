from app.db import SessionLocal
from app.models import Product, ProductSubtype, Subtype


def delete_subtype(sub: str):
    db = SessionLocal()
    sub = db.query(ProductSubtype).filter(ProductSubtype.name == sub).first()
    if sub:
        db.delete(sub)
        db.commit()
        print(f"Subtype '{sub}' is deleted")
    else:
        print(f"Subtype '{sub} is not found")
    db.close()

if __name__ == "__main__":
    delete_subtype("Ise cream")