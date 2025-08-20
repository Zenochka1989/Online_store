from sqlalchemy import Table, insert, MetaData
import json
from sqlalchemy import create_engine
from deploying_with_container.app.config import settings_env
from datetime import datetime

pg_engine = create_engine(settings_env.DATABASE_URL)
pg_meta = MetaData()
pg_meta.reflect(bind=pg_engine)
tracking_events = Table('tracking_events', pg_meta, autoload_with=pg_engine)

print(tracking_events.columns.keys())

new_event = {
    "event_type": "visit",
    "timestamp": datetime.now(),
    "data": json.dumps({"ip": "51.159.195.66", "geo": {"country": "FR", "region": "Île-de-France", "city": "Paris"}}),
    "page": "",           # обязательное поле
    "user_agent": "",     # обязательное, если NOT NULL
    "client_ip": "",      # обязательное, если NOT NULL
    "received_at": datetime.now(),
    "time_spent": 0,
    "geo": json.dumps({"lat": None, "lng": None}),
    "country": "FR",
    "region": "Île-de-France"

}

with pg_engine.connect() as conn:
    conn.execute(insert(tracking_events).values(new_event))