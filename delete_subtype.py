from deploying_with_container.app.db import SessionLocal
from deploying_with_container.app.models import Product, ProductSubtype, Subtype
from deploying_with_container.app.routes.dependencies import load_settings, save_settings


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
        name_to_remove = sub.name
        db.delete(sub)
        db.commit()
        print(f"Deleted subtype with id={subtype_id}")

        settings = load_settings()
        cleaned_subtypes = []
        for s in settings.get("product_subtypes", []):

            s_clean = s.replace("[", "").replace("]", "").replace("\"", "").replace("'", "").strip()
            if s_clean and s_clean != name_to_remove:
                cleaned_subtypes.append(s_clean)
        settings["product_subtypes"] = cleaned_subtypes
        save_settings(settings)
        print(f"Updated settings, removed subtype '{name_to_remove}' if it existed")
    else:
        print(f"Subtype with id={subtype_id} not found")
    db.close()

if __name__ == "__main__":

    ids_to_delete = []
    for _id in ids_to_delete:
        delete_subtype_by_id(_id)


