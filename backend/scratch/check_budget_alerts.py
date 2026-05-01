import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Alert

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

alerts = db.query(Alert).filter(Alert.type == 'BUDGET').all()
print(f"--- Budget Alerts ({len(alerts)}) ---")
for a in alerts:
    print(f"User: {a.user_id}, Message: {a.message}, Created: {a.created_at}")

db.close()
