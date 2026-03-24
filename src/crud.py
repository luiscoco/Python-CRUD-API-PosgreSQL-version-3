from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas
from decimal import Decimal
from fastapi import HTTPException

# --- Customers ---
def get_customers_advanced(db: Session, name: str = None, email: str = None, skip: int = 0, limit: int = 100):
    query = db.query(models.Customer)
    if name:
        query = query.filter(models.Customer.name.ilike(f"%{name}%"))
    if email:
        query = query.filter(models.Customer.email.ilike(f"%{email}%"))
    query = query.order_by(models.Customer.id.asc())
    return query.offset(skip).limit(limit).all()

def get_customers(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Customer).order_by(models.Customer.id.asc()).offset(skip).limit(limit).all()

def get_customer_by_email(db: Session, email: str):
    return db.query(models.Customer).filter(models.Customer.email == email).first()

def create_customer(db: Session, customer: schemas.CustomerCreate):
    db_customer = models.Customer(name=customer.name, email=customer.email, phone=customer.phone)
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer

def get_customer(db: Session, customer_id: int):
    return db.query(models.Customer).filter(models.Customer.id == customer_id).first()

def update_customer(db: Session, customer_id: int, customer: schemas.CustomerCreate):
    db_customer = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if db_customer:
        db_customer.name = customer.name
        db_customer.email = customer.email
        db_customer.phone = customer.phone
        db.commit()
        db.refresh(db_customer)
    return db_customer

def delete_customer(db: Session, customer_id: int):
    db_customer = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if db_customer:
        db.delete(db_customer)
        db.commit()
    return db_customer

# --- Accounts ---
def create_account(db: Session, customer_id: int, account: schemas.AccountCreate):
    db_account = models.Account(
        customer_id=customer_id,
        account_type=account.account_type,
        currency=account.currency
    )
    db.add(db_account)
    db.commit()
    db.refresh(db_account)
    return db_account

def get_accounts(db: Session, customer_id: int):
    return db.query(models.Account).filter(models.Account.customer_id == customer_id).all()

def get_account(db: Session, account_id: int):
    return db.query(models.Account).filter(models.Account.id == account_id).first()

# --- Transactions ---
def deposit(db: Session, account_id: int, amount: Decimal, description: str = None):
    account = db.query(models.Account).filter(models.Account.id == account_id).with_for_update().first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.status != "active":
        raise HTTPException(status_code=400, detail="Account is not active")

    transaction = models.Transaction(
        account_id=account_id,
        type=models.TransactionType.deposit,
        amount=amount,
        description=description
    )
    account.balance += amount
    
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction

def withdraw(db: Session, account_id: int, amount: Decimal, description: str = None):
    account = db.query(models.Account).filter(models.Account.id == account_id).with_for_update().first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.status != "active":
        raise HTTPException(status_code=400, detail="Account is not active")
    if account.balance < amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    transaction = models.Transaction(
        account_id=account_id,
        type=models.TransactionType.withdrawal,
        amount=-amount,
        description=description
    )
    account.balance -= amount
    
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction

def transfer(db: Session, from_account_id: int, to_account_id: int, amount: Decimal, description: str = None):
    if from_account_id == to_account_id:
        raise HTTPException(status_code=400, detail="Cannot transfer to the same account")

    # Order accounts to prevent deadlock
    accounts = db.query(models.Account).filter(models.Account.id.in_([from_account_id, to_account_id])).order_by(models.Account.id).with_for_update().all()
    account_map = {acc.id: acc for acc in accounts}
    
    if len(accounts) != 2:
        raise HTTPException(status_code=404, detail="One or both accounts not found")
        
    from_account = account_map[from_account_id]
    to_account = account_map[to_account_id]

    if from_account.status != "active" or to_account.status != "active":
        raise HTTPException(status_code=400, detail="One or both accounts are inactive")
    if from_account.balance < amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")
    if from_account.currency != to_account.currency:
        raise HTTPException(status_code=400, detail="Cross-currency transfers not supported")

    from_account.balance -= amount
    to_account.balance += amount

    transaction_out = models.Transaction(
        account_id=from_account_id,
        related_account_id=to_account_id,
        type=models.TransactionType.transfer,
        amount=-amount,
        description=description or "Transfer Out"
    )
    
    transaction_in = models.Transaction(
        account_id=to_account_id,
        related_account_id=from_account_id,
        type=models.TransactionType.transfer,
        amount=amount,
        description=description or "Transfer In"
    )

    db.add(transaction_out)
    db.add(transaction_in)
    db.commit()
    db.refresh(transaction_out)
    return transaction_out

# --- Advanced SQL / Aggregations ---
def get_customer_summary(db: Session, customer_id: int):
    customer = get_customer(db, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    accounts = get_accounts(db, customer_id)
    
    # Advanced SQL using core to calculate total balance efficiently
    total_balance = db.query(func.coalesce(func.sum(models.Account.balance), 0)).filter(
        models.Account.customer_id == customer_id,
        models.Account.status == "active"
    ).scalar()

    return schemas.CustomerFinancialSummary(
        customer=customer,
        accounts=accounts,
        total_balance=total_balance
    )
