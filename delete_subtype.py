from app.db import SessionLocal
from app.models import Product, ProductSubtype, Subtype


def print_all_subtypes():
    db = SessionLocal()
    subs = db.query(ProductSubtype).all()
    for s in subs:
        print(f"ID: {s.id}, Name (repr): {repr(s.name)}")
    db.close()

if __name__ == "__main__":
    print_all_subtypes()


def delete_subtype_by_id(subtype_id):
    db = SessionLocal()
    sub = db.query(ProductSubtype).filter(ProductSubtype.id == subtype_id).first()
    if sub:
        db.delete(sub)
        db.commit()
        print(f"Deleted subtype with id={subtype_id}")
    else:
        print(f"Subtype with id={subtype_id} not found")
    db.close()

if __name__ == "__main__":

    ids_to_delete = [1]
    for _id in ids_to_delete:
        delete_subtype_by_id(_id)


