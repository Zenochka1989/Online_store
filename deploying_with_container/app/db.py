from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from deploying_with_container.app.config import settings_env
from sqlalchemy.orm import Session
from sqlalchemy import text



engine = create_engine(settings_env.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

Base.metadata.create_all(bind=engine)

try:
    with engine.connect() as conn:
        print("Connection successful!")
except Exception as e:
    print("Connection error:", e)

def sync_sequences(engine):
    with Session(engine) as session:
        for table_name, table in Base.metadata.tables.items():
            pk_column = [c for c in table.columns if c.primary_key]
            if not pk_column:
                continue
            pk_name = pk_column[0].name
            seq_name = f"{table_name}_{pk_name}_seq"
            stmt = text(f"""
                SELECT setval('{seq_name}', COALESCE((SELECT MAX({pk_name}) FROM {table_name}), 1), true)
            """)
            session.execute(stmt)
        session.commit()
sync_sequences(engine)





