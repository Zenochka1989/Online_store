from app.models import ProductSubtype, Product
from app.db import SessionLocal
import ast
from sqlalchemy import or_

def fix_and_clean_product_subtypes():
    db = SessionLocal()

    # Находим подтипы, где в имени есть [ или ]
    bad_subtypes = db.query(ProductSubtype).filter(
        or_(
            ProductSubtype.name.like("%[%"),
            ProductSubtype.name.like("%]%"),
        )
    ).all()

    for bad in bad_subtypes:
        try:
            # Пробуем распарсить строку в список
            names = ast.literal_eval(bad.name)
            if isinstance(names, list):
                for name in names:
                    # Убираем пробелы и нормализуем регистр
                    clean_name = name.strip().capitalize()

                    # Ищем или создаём новый подтип
                    existing = db.query(ProductSubtype).filter_by(name=clean_name).first()
                    if not existing:
                        existing = ProductSubtype(name=clean_name)
                        db.add(existing)
                        db.commit()
                        db.refresh(existing)
                        print(f"Создан подтип: {clean_name} (id={existing.id})")

                    # Переносим товары на новый подтип
                    products = db.query(Product).filter(Product.product_subtype_id == bad.id).all()
                    for p in products:
                        p.product_subtype_id = existing.id
                        print(f"Товар '{p.name}' теперь имеет подтип '{clean_name}'")

            # После переноса — удаляем кривой подтип
            db.delete(bad)
            db.commit()
            print(f"Удалён кривой подтип: {bad.name}")

        except Exception as e:
            print(f"Ошибка при обработке {bad.name}: {e}")


if __name__ == "__main__":
    fix_and_clean_product_subtypes()