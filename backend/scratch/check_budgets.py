import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Budget, Category

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

budgets = db.query(Budget).all()
print(f"--- Budgets ---")
for b in budgets:
    print(f"ID: {b.id}, UserID: {b.user_id}, Name: {b.name}, Total: {b.total_amount}")

db.close()
