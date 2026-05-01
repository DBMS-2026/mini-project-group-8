import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Transaction, Category, User

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

txs = db.query(Transaction).order_by(Transaction.id.desc()).limit(10).all()
print(f"--- Recent Transactions ---")
for t in txs:
    cat = db.query(Category).filter(Category.id == t.category_id).first()
    cat_name = cat.name if cat else "Unknown"
    user = db.query(User).filter(User.id == t.user_id).first()
    user_name = user.username if user else "Unknown"
    print(f"ID: {t.id}, User: {user_name}, Amount: {t.amount}, Cat: {cat_name}, Date: {t.transaction_date}")

db.close()
