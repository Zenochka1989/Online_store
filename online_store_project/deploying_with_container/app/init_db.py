from deploying_with_container.app.db import Base, engine
from deploying_with_container.app import models

print("🔧 Creating tables in the database...")
Base.metadata.create_all(bind=engine)
print("✅ Tables has been successfully ceated.")