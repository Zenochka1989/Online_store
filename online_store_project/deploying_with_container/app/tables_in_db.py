from sqlalchemy import create_engine, text, inspect
from deploying_with_container.app.config import settings_env


engine = create_engine(settings_env.DATABASE_URL)

inspector = inspect(engine)
tables = inspector.get_table_names(schema="public")

with engine.connect() as conn:
    for table_name in tables:
        print(f"\nTable: {table_name}")
        try:
            result = conn.execute(text(f"SELECT * FROM {table_name} LIMIT 5"))
            rows = result.fetchall()
            if rows:
                print([col for col in result.keys()])
                for row in rows:
                    print(row)
            else:
                print("Table is empty.")
        except Exception as e:
            print(f"Error reading the table {table_name}: {e}")


