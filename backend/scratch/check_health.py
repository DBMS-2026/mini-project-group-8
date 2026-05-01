import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import User, Transaction, Category

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

users = db.query(User).all()
for u in users:
    print(f"User: {u.username}, Health Score: {u.health_score}")

db.close()
