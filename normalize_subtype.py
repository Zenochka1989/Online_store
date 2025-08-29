from deploying_with_container.app.models import ProductSubtype, Product
from deploying_with_container.app.db import SessionLocal
import ast
from sqlalchemy import or_

def fix_and_clean_product_subtypes():
    db = SessionLocal()

    bad_subtypes = db.query(ProductSubtype).filter(
        or_(
            ProductSubtype.name.like("%[%"),
            ProductSubtype.name.like("%]%"),
        )
    ).all()

    for bad in bad_subtypes:
        try:
            names = ast.literal_eval(bad.name)
            if isinstance(names, list):
                for name in names:
                    clean_name = name.strip().capitalize()
                    existing = db.query(ProductSubtype).filter_by(name=clean_name).first()
                    if not existing:
                        existing = ProductSubtype(name=clean_name)
                        db.add(existing)
                        db.commit()
                        db.refresh(existing)
                        print(f"A subtype has been created: {clean_name} (id={existing.id})")

                    products = db.query(Product).filter(Product.product_subtype_id == bad.id).all()
                    for p in products:
                        p.product_subtype_id = existing.id
                        print(f"Product '{p.name}' has a subtype '{clean_name}'")

            db.delete(bad)
            db.commit()
            print(f"Unsuitable subtype removed: {bad.name}")

        except Exception as e:
            print(f"Error processing {bad.name}: {e}")


if __name__ == "__main__":
    fix_and_clean_product_subtypes()