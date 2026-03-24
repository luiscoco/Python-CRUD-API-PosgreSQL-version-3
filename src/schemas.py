from pydantic import BaseModel, ConfigDict, confloat, Field
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from .models import AccountType, TransactionType

class CustomerBase(BaseModel):
    name: str
    email: str
    phone: str

class CustomerCreate(CustomerBase):
    pass

class Customer(CustomerBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AccountBase(BaseModel):
    account_type: AccountType = AccountType.checking
    currency: str = Field(default="EUR", max_length=3)

class AccountCreate(AccountBase):
    pass

class Account(AccountBase):
    id: int
    customer_id: int
    balance: Decimal
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TransactionBase(BaseModel):
    amount: Decimal = Field(gt=0)
    description: Optional[str] = None

class DepositCreate(TransactionBase):
    pass

class WithdrawalCreate(TransactionBase):
    pass

class TransferCreate(TransactionBase):
    from_account_id: int
    to_account_id: int

class Transaction(BaseModel):
    id: int
    account_id: int
    type: TransactionType
    amount: Decimal
    timestamp: datetime
    description: Optional[str]
    related_account_id: Optional[int]

    model_config = ConfigDict(from_attributes=True)

class CustomerFinancialSummary(BaseModel):
    customer: Customer
    accounts: List[Account]
    total_balance: Decimal
