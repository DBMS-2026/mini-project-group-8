import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Category, User

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

cats = db.query(Category).all()
print(f"--- All Categories ---")
for c in cats:
    owner = db.query(User).filter(User.id == c.user_id).first()
    owner_name = owner.username if owner else "Unknown"
    print(f"ID: {c.id}, Name: {c.name}, Limit: {c.monthly_budget_limit}, Owner: {owner_name}")

db.close()
