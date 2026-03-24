import logging
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from sqlalchemy.orm import Session
from typing import List, Optional

from . import crud, models, schemas
from .database import SessionLocal, engine

# Setup Logging for Enterprise environment observability
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Luxoft Banking API")

# Security
API_KEY_NAME = "X-Bank-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

def verify_api_key(api_key: str = Security(api_key_header)):
    # In a real app, validate against DB or secrets manager
    if api_key != "enterprise-secure-key-2026":
        raise HTTPException(status_code=403, detail="Could not validate credentials")
    return api_key

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def read_root():
    logger.info("Root endpoint accessed")
    return {"message": "Welcome to the Enterprise Banking API"}

# --- Customers ---
@app.get("/customers/search", response_model=List[schemas.Customer])
def search_customers(
    name: Optional[str] = None, 
    email: Optional[str] = None, 
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    logger.info(f"Searching customers - name: {name}, email: {email}, skip: {skip}, limit: {limit}")
    customers = crud.get_customers_advanced(db, name=name, email=email, skip=skip, limit=limit)
    return customers

@app.post("/customers/", response_model=schemas.Customer)
def create_customer(customer: schemas.CustomerCreate, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Attempting to create customer with email: {customer.email}")
    db_customer = crud.get_customer_by_email(db, email=customer.email)
    if db_customer:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    return crud.create_customer(db=db, customer=customer)

@app.get("/customers/{customer_id}", response_model=schemas.Customer)
def read_customer(customer_id: int, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    db_customer = crud.get_customer(db, customer_id=customer_id)
    if db_customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return db_customer

@app.get("/customers/{customer_id}/summary", response_model=schemas.CustomerFinancialSummary)
def get_customer_summary(customer_id: int, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Fetching financial summary for customer ID: {customer_id}")
    return crud.get_customer_summary(db=db, customer_id=customer_id)

# --- Accounts ---
@app.post("/customers/{customer_id}/accounts", response_model=schemas.Account)
def create_account(customer_id: int, account: schemas.AccountCreate, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Creating account for customer ID: {customer_id}")
    # Verify customer exists
    db_customer = crud.get_customer(db, customer_id=customer_id)
    if not db_customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    return crud.create_account(db=db, customer_id=customer_id, account=account)

@app.get("/customers/{customer_id}/accounts", response_model=List[schemas.Account])
def get_customer_accounts(customer_id: int, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    return crud.get_accounts(db=db, customer_id=customer_id)

# --- Transactions ---
@app.post("/accounts/{account_id}/deposit", response_model=schemas.Transaction)
def deposit_funds(account_id: int, transaction: schemas.DepositCreate, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Processing deposit of {transaction.amount} into account ID: {account_id}")
    return crud.deposit(db=db, account_id=account_id, amount=transaction.amount, description=transaction.description)

@app.post("/accounts/{account_id}/withdraw", response_model=schemas.Transaction)
def withdraw_funds(account_id: int, transaction: schemas.WithdrawalCreate, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Processing withdrawal of {transaction.amount} from account ID: {account_id}")
    return crud.withdraw(db=db, account_id=account_id, amount=transaction.amount, description=transaction.description)

@app.post("/transactions/transfer", response_model=schemas.Transaction)
def transfer_funds(transaction: schemas.TransferCreate, db: Session = Depends(get_db), api_key: str = Depends(verify_api_key)):
    logger.info(f"Processing transfer of {transaction.amount} from {transaction.from_account_id} to {transaction.to_account_id}")
    return crud.transfer(
        db=db, 
        from_account_id=transaction.from_account_id, 
        to_account_id=transaction.to_account_id, 
        amount=transaction.amount, 
        description=transaction.description
    )
