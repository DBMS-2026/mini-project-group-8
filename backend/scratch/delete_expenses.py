import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import GroupExpense

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:9492@localhost:5432/smartspend")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

# IDs to delete: 1 (taj), 4 (food)
ids_to_delete = [1, 4]

for eid in ids_to_delete:
    expense = db.query(GroupExpense).filter(GroupExpense.id == eid).first()
    if expense:
        print(f"Deleting expense {eid}: {expense.description}")
        db.delete(expense)
    else:
        print(f"Expense {eid} not found")

db.commit()
db.close()
print("Deletion complete.")
