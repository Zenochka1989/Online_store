from sqlalchemy import create_engine, text, inspect


engine = create_engine("postgresql://zinaida:6Iulya1989!@localhost:5432/mydatabase")

inspector = inspect(engine)
tables = inspector.get_table_names(schema="public")

with engine.connect() as conn:
    for table_name in tables:
        print(f"\nТаблица: {table_name}")
        try:
            result = conn.execute(text(f"SELECT * FROM {table_name} LIMIT 5"))
            rows = result.fetchall()
            if rows:
                # Выводим имена колонок
                print([col for col in result.keys()])
                # Выводим строки
                for row in rows:
                    print(row)
            else:
                print("Таблица пуста.")
        except Exception as e:
            print(f"Ошибка при чтении таблицы {table_name}: {e}")


