from sqlalchemy.orm import Session, selectinload
import models, schemas
from passlib.context import CryptContext
from sqlalchemy import func
from datetime import date

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username, 
        email=user.email, 
        password_hash=hashed_password,
        full_name=user.full_name,
        phone_number=user.phone_number,
        avatar_url=user.avatar_url
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        return None
    
    update_data = user_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_user, key, value)
    
    db.commit()
    db.refresh(db_user)
    return db_user
    
    # Add default categories
    default_categories = [
        ("Salary", models.TransactionType.INCOME, None),
        ("Groceries", models.TransactionType.EXPENSE, 5000.0),
        ("Rent", models.TransactionType.EXPENSE, 15000.0),
        ("Entertainment", models.TransactionType.EXPENSE, 2000.0),
        ("Transport", models.TransactionType.EXPENSE, 3000.0),
        ("Shopping", models.TransactionType.EXPENSE, 5000.0),
    ]
    for name, t_type, limit in default_categories:
        db_cat = models.Category(name=name, transaction_type=t_type, monthly_budget_limit=limit, user_id=db_user.id)
        db.add(db_cat)
        db.flush() # flush to get db_cat.id
        if limit is not None:
            db_budget = models.Budget(user_id=db_user.id, name=name, amount=limit)
            db_budget.categories.append(db_cat)
            db.add(db_budget)
    db.commit()
    
    return db_user

def create_category(db: Session, category: schemas.CategoryCreate, user_id: int):
    db_category = models.Category(**category.dict(), user_id=user_id)
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category

def get_categories(db: Session, user_id: int):
    return db.query(models.Category).filter(models.Category.user_id == user_id).all()

def create_transaction(db: Session, transaction: schemas.TransactionCreate, user_id: int):
    db_transaction = models.Transaction(**transaction.dict(), user_id=user_id)
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

def get_transactions(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    return db.query(models.Transaction).filter(models.Transaction.user_id == user_id).order_by(models.Transaction.transaction_date.desc(), models.Transaction.id.desc()).offset(skip).limit(limit).all()

def update_transaction(db: Session, transaction_id: int, transaction_update: schemas.TransactionUpdate, user_id: int):
    db_tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id, models.Transaction.user_id == user_id).first()
    if not db_tx:
        return None
    
    if transaction_update.category_id is not None:
        db_tx.category_id = transaction_update.category_id
    if transaction_update.amount is not None:
        db_tx.amount = transaction_update.amount
    if transaction_update.transaction_date is not None:
        db_tx.transaction_date = transaction_update.transaction_date
    if transaction_update.description is not None:
        db_tx.description = transaction_update.description
    if transaction_update.currency is not None:
        db_tx.currency = transaction_update.currency
        
    db.commit()
    db.refresh(db_tx)
    return db_tx

def delete_transaction(db: Session, transaction_id: int, user_id: int):
    db_tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id, models.Transaction.user_id == user_id).first()
    if not db_tx:
        return False
    db.delete(db_tx)
    db.commit()
    return True

def get_alerts(db: Session, user_id: int):
    # First, run a sweep for subscriptions
    check_subscription_alerts(db, user_id)
    return db.query(models.Alert).filter(models.Alert.user_id == user_id).order_by(models.Alert.created_at.desc()).all()

def mark_alert_as_read(db: Session, alert_id: int, user_id: int):
    db_alert = db.query(models.Alert).filter(models.Alert.id == alert_id, models.Alert.user_id == user_id).first()
    if db_alert:
        db_alert.is_read = True
        db.commit()
        db.refresh(db_alert)
    return db_alert

def check_subscription_alerts(db: Session, user_id: int):
    from datetime import date, timedelta
    today = date.today()
    three_days_later = today + timedelta(days=3)
    
    # Find active subscriptions due soon or overdue
    subs = db.query(models.Subscription).filter(
        models.Subscription.user_id == user_id,
        models.Subscription.is_active == True
    ).all()
    
    for sub in subs:
        # Check if overdue
        if sub.next_billing_date < today:
            msg = f"Subscription Overdue: {sub.name} (Due: {sub.next_billing_date})"
            # Avoid duplicate alerts for the same thing today
            existing = db.query(models.Alert).filter(
                models.Alert.user_id == user_id,
                models.Alert.type == models.AlertType.SUBSCRIPTION,
                models.Alert.message.like(f"Subscription Overdue: {sub.name}%"),
                models.Alert.created_at >= today
            ).first()
            
            if not existing:
                db_alert = models.Alert(
                    user_id=user_id,
                    type=models.AlertType.SUBSCRIPTION,
                    priority=models.AlertPriority.CRITICAL,
                    message=msg,
                    link='/subscriptions'
                )
                db.add(db_alert)
                
        # Check if due soon (next 3 days)
        elif sub.next_billing_date <= three_days_later:
            msg = f"Upcoming Payment: {sub.name} is due on {sub.next_billing_date}"
            existing = db.query(models.Alert).filter(
                models.Alert.user_id == user_id,
                models.Alert.type == models.AlertType.SUBSCRIPTION,
                models.Alert.message.like(f"Upcoming Payment: {sub.name}%"),
                models.Alert.created_at >= today
            ).first()
            
            if not existing:
                db_alert = models.Alert(
                    user_id=user_id,
                    type=models.AlertType.SUBSCRIPTION,
                    priority=models.AlertPriority.WARNING,
                    message=msg,
                    link='/subscriptions'
                )
                db.add(db_alert)
                
    db.commit()


def create_budget(db: Session, budget: schemas.BudgetCreate, user_id: int):
    category_ids = list(dict.fromkeys(budget.category_ids))
    categories = (
        db.query(models.Category)
        .filter(models.Category.user_id == user_id, models.Category.id.in_(category_ids))
        .all()
    )
    if len(categories) != len(category_ids):
        raise ValueError("One or more categories are invalid")

    db_budget = models.Budget(user_id=user_id, name=budget.name, amount=budget.amount)
    db_budget.categories = categories
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    # Force load the categories relationship
    db.refresh(db_budget, ['categories'])
    return db_budget


def get_budgets(db: Session, user_id: int):
    return (
        db.query(models.Budget)
        .options(selectinload(models.Budget.categories))
        .filter(models.Budget.user_id == user_id)
        .order_by(models.Budget.created_at.desc())
        .all()
    )


def get_budget(db: Session, budget_id: int, user_id: int):
    return (
        db.query(models.Budget)
        .options(selectinload(models.Budget.categories))
        .filter(models.Budget.id == budget_id, models.Budget.user_id == user_id)
        .first()
    )


def update_budget(db: Session, budget_id: int, budget_update: schemas.BudgetUpdate, user_id: int):
    db_budget = db.query(models.Budget).filter(models.Budget.id == budget_id, models.Budget.user_id == user_id).first()
    if not db_budget:
        return None

    if budget_update.name is not None:
        db_budget.name = budget_update.name
    if budget_update.amount is not None:
        db_budget.amount = budget_update.amount
    if budget_update.category_ids is not None:
        category_ids = list(dict.fromkeys(budget_update.category_ids))
        categories = (
            db.query(models.Category)
            .filter(models.Category.user_id == user_id, models.Category.id.in_(category_ids))
            .all()
        )
        if len(categories) != len(category_ids):
            raise ValueError("One or more categories are invalid")
        db_budget.categories = categories

    db.commit()
    db.refresh(db_budget)
    return db_budget


def delete_budget(db: Session, budget_id: int, user_id: int):
    db_budget = db.query(models.Budget).filter(models.Budget.id == budget_id, models.Budget.user_id == user_id).first()
    if not db_budget:
        return False
    db.delete(db_budget)
    db.commit()
    return True

# Analytics Queries
def get_monthly_overview(db: Session, user_id: int, year: int):
    # Returns monthly spending
    result = db.query(
        func.to_char(models.Transaction.transaction_date, 'Mon').label('month'),
        func.sum(models.Transaction.amount).label('total')
    ).join(models.Category).filter(
        models.Transaction.user_id == user_id,
        models.Category.transaction_type == models.TransactionType.EXPENSE,
        func.extract('year', models.Transaction.transaction_date) == year
    ).group_by(
        func.to_char(models.Transaction.transaction_date, 'Mon'),
        func.extract('month', models.Transaction.transaction_date)
    ).order_by(
        func.extract('month', models.Transaction.transaction_date)
    ).all()
    
    return [{"name": r.month, "amount": r.total} for r in result]

def get_spending_by_category(db: Session, user_id: int):
    result = db.query(
        models.Category.name,
        func.sum(models.Transaction.amount).label('total')
    ).join(models.Transaction).filter(
        models.Transaction.user_id == user_id,
        models.Category.transaction_type == models.TransactionType.EXPENSE
    ).group_by(models.Category.name).all()
    
    total_spent = sum(r.total for r in result) if result else 0
    if total_spent == 0:
        return []
        
    colors = ['#10B981', '#3B82F6', '#F59E0B', '#8B5CF6', '#EC4899', '#6366F1']
    return [
        {
            "name": r.name,
            "value": round((r.total / total_spent) * 100, 1),
            "amount": r.total,
            "color": colors[i % len(colors)]
        }
        for i, r in enumerate(result)
    ]

import random
import string

def generate_invite_code(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def create_group(db: Session, group: schemas.GroupCreate, user_id: int):
    # Generate unique invite code
    while True:
        code = generate_invite_code()
        if not db.query(models.Group).filter(models.Group.invite_code == code).first():
            break
            
    db_group = models.Group(name=group.name, invite_code=code, created_by=user_id)
    db.add(db_group)
    db.commit()
    db.refresh(db_group)
    
    # Add creator as a member
    db_member = models.GroupMember(group_id=db_group.id, user_id=user_id)
    db.add(db_member)
    db.commit()
    
    return db_group

def join_group(db: Session, invite_code: str, user_id: int):
    group = db.query(models.Group).filter(models.Group.invite_code == invite_code).first()
    if not group:
        return None
        
    # Check if already a member
    existing_member = db.query(models.GroupMember).filter(
        models.GroupMember.group_id == group.id,
        models.GroupMember.user_id == user_id
    ).first()
    
    if not existing_member:
        db_member = models.GroupMember(group_id=group.id, user_id=user_id)
        db.add(db_member)
        db.commit()
        
    return group

def get_user_groups(db: Session, user_id: int):
    # Get all groups where the user is a member
    member_groups = db.query(models.Group).join(models.GroupMember).filter(models.GroupMember.user_id == user_id).all()
    return member_groups

def get_group(db: Session, group_id: int):
    return db.query(models.Group).options(
        selectinload(models.Group.members).selectinload(models.GroupMember.user)
    ).filter(models.Group.id == group_id).first()

def delete_group(db: Session, group_id: int, user_id: int):
    group = db.query(models.Group).filter(models.Group.id == group_id, models.Group.created_by == user_id).first()
    if not group:
        return False
        
    # Delete related members and expenses
    db.query(models.GroupMember).filter(models.GroupMember.group_id == group_id).delete()
    db.query(models.GroupExpense).filter(models.GroupExpense.group_id == group_id).delete()
    
    db.delete(group)
    db.commit()
    return True

def leave_group(db: Session, group_id: int, user_id: int):
    member = db.query(models.GroupMember).filter(
        models.GroupMember.group_id == group_id,
        models.GroupMember.user_id == user_id
    ).first()
    
    if not member:
        return False
        
    db.delete(member)
    db.commit()
    return True

def create_group_expense(db: Session, expense: schemas.GroupExpenseCreate, group_id: int, user_id: int):
    db_expense = models.GroupExpense(
        group_id=group_id,
        paid_by=user_id,
        amount=expense.amount,
        description=expense.description,
        is_settlement=expense.is_settlement
    )
    db.add(db_expense)
    db.flush() # Get ID
    
    for split in expense.splits:
        db_split = models.GroupExpenseSplit(
            expense_id=db_expense.id,
            user_id=split.user_id,
            amount=split.amount,
            is_paid=split.is_paid
        )
        db.add(db_split)
        
    db.commit()
    db.refresh(db_expense)
    
    # Force load relationships
    db.refresh(db_expense, ['payer', 'splits'])
    return db_expense

def get_group_expenses(db: Session, group_id: int):
    return db.query(models.GroupExpense).options(
        selectinload(models.GroupExpense.payer),
        selectinload(models.GroupExpense.splits).selectinload(models.GroupExpenseSplit.user)
    ).filter(models.GroupExpense.group_id == group_id).order_by(models.GroupExpense.date.desc()).all()

def update_group_expense_split(db: Session, split_id: int, is_paid: bool, user_id: int):
    # Check if the current user is the one who paid for the expense (only they can mark it as paid)
    # OR if the user is the one who owed (they can mark it as paid if they want to track it)
    # Usually Splitwise only lets the receiver confirm. But let's allow both for simplicity or follow a rule.
    # The user said "they can update to be completed", implying the one who paid or the one who owes.
    db_split = db.query(models.GroupExpenseSplit).join(models.GroupExpense).filter(
        models.GroupExpenseSplit.id == split_id
    ).first()
    
    if not db_split:
        return None
        
    # Security check: only payer or the ower can change status
    if db_split.expense.paid_by != user_id and db_split.user_id != user_id:
        return None
        
    db_split.is_paid = is_paid
    db.commit()
    db.refresh(db_split)
    return db_split

def get_group_balances(db: Session, group_id: int):
    group = get_group(db, group_id)
    if not group:
        return []
        
    members = group.members
    if not members:
        return []
        
    expenses = get_group_expenses(db, group_id)
    
    balances = {m.user_id: 0.0 for m in members}
    
    for exp in expenses:
        if exp.is_settlement:
            # Special case for settlement transactions if we use them
            # For now let's assume splits handle everything
            continue
            
        # Add total amount to payer's balance
        balances[exp.paid_by] += exp.amount
        
        for s in exp.splits:
            if s.user_id == exp.paid_by:
                # Payer's own share: they don't owe anyone, but it's not "owed to them" either
                balances[exp.paid_by] -= s.amount
            elif s.is_paid:
                # Already paid back to the payer
                balances[exp.paid_by] -= s.amount
                # s.user_id's balance doesn't change because they paid it off
            else:
                # Still owes to the payer
                balances[s.user_id] -= s.amount
                
    result = []
    for m in members:
        result.append(schemas.GroupBalance(
            user_id=m.user_id,
            username=m.user.username,
            balance=round(balances[m.user_id], 2)
        ))
        
    return result

def create_subscription(db: Session, subscription: schemas.SubscriptionCreate, user_id: int):
    db_sub = models.Subscription(**subscription.dict(), user_id=user_id)
    db.add(db_sub)
    db.commit()
    db.refresh(db_sub)
    return db_sub

def get_subscriptions(db: Session, user_id: int):
    return db.query(models.Subscription).filter(models.Subscription.user_id == user_id).order_by(models.Subscription.next_billing_date.asc()).all()

def delete_subscription(db: Session, sub_id: int, user_id: int):
    db_sub = db.query(models.Subscription).filter(models.Subscription.id == sub_id, models.Subscription.user_id == user_id).first()
    if not db_sub:
        return False
    db_sub.is_active = False
    db.commit()
    return True

def update_subscription_next_billing(db: Session, sub_id: int, user_id: int):
    import datetime
    import calendar
    
    db_sub = db.query(models.Subscription).filter(models.Subscription.id == sub_id, models.Subscription.user_id == user_id).first()
    if not db_sub:
        return None
    
    current_date = db_sub.next_billing_date
    if db_sub.billing_cycle == "MONTHLY":
        # Calculate next month
        month = current_date.month
        year = current_date.year
        if month == 12:
            month = 1
            year += 1
        else:
            month += 1
        
        # Handle end of month (e.g. Jan 31 -> Feb 28)
        last_day_of_month = calendar.monthrange(year, month)[1]
        day = min(current_date.day, last_day_of_month)
        
        db_sub.next_billing_date = datetime.date(year, month, day)
        
    elif db_sub.billing_cycle == "QUARTERLY":
        # Calculate next 3 months
        month = current_date.month + 3
        year = current_date.year
        if month > 12:
            month -= 12
            year += 1
        
        last_day_of_month = calendar.monthrange(year, month)[1]
        day = min(current_date.day, last_day_of_month)
        db_sub.next_billing_date = datetime.date(year, month, day)
        
    elif db_sub.billing_cycle == "YEARLY":
        # Calculate next year
        year = current_date.year + 1
        month = current_date.month
        day = current_date.day
        
        # Handle leap year (Feb 29 -> Feb 28)
        if month == 2 and day == 29 and not calendar.isleap(year):
            day = 28
        
        db_sub.next_billing_date = datetime.date(year, month, day)
    
    db.commit()
    db.refresh(db_sub)
    return db_sub
