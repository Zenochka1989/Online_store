from deploying_with_container.app.db import Base, engine
from deploying_with_container.app import models

Base.metadata.create_all(bind=engine)
print("Tables have been successfully created!")