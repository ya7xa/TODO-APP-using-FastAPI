from backend.database import Base, engine
import backend.models as models  # make sure models.py defines User and Todo

# Create all tables
Base.metadata.create_all(bind=engine)

print("Database created successfully!")
