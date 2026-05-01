import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Category

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

cats = db.query(Category).all()
for c in cats:
    print(f"ID: {c.id}, Name: {c.name}, Type: {c.transaction_type}")

db.close()
