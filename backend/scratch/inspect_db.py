import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Group, GroupExpense, Base

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

print("--- Groups ---")
groups = db.query(Group).all()
for g in groups:
    print(f"ID: {g.id}, Name: {g.name}")

print("\n--- Expenses ---")
expenses = db.query(GroupExpense).all()
for e in expenses:
    print(f"ID: {e.id}, GroupID: {e.group_id}, Desc: {e.description}, Amount: {e.amount}")

db.close()
