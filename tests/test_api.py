import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.main import app, get_db
from src.database import Base

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

headers = {"X-Bank-API-Key": "enterprise-secure-key-2026"}

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def run_around_tests():
    # Setup
    Base.metadata.create_all(bind=engine)
    yield
    # Teardown
    Base.metadata.drop_all(bind=engine)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Enterprise Banking API"}

def test_create_customer():
    response = client.post(
        "/customers/",
        json={"name": "John Doe", "email": "john.doe@example.com", "phone": "1234567890"},
        headers=headers
    )
    assert response.status_code == 200
    assert response.json()["name"] == "John Doe"
    assert response.json()["email"] == "john.doe@example.com"
    assert "id" in response.json()

def test_search_customers():
    client.post(
        "/customers/",
        json={"name": "Alice Smith", "email": "alice@example.com", "phone": "123"},
        headers=headers
    )
    
    response = client.get("/customers/search?name=Alice", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["name"] == "Alice Smith"

def test_banking_operations():
    # 1. Create a customer
    resp_cust = client.post("/customers/", json={"name": "Bank User", "email": "bank@example.com", "phone": "000"}, headers=headers)
    customer_id = resp_cust.json()["id"]

    # 2. Create account
    resp_acc = client.post(f"/customers/{customer_id}/accounts", json={"account_type": "checking", "currency": "EUR"}, headers=headers)
    assert resp_acc.status_code == 200
    account_id = resp_acc.json()["id"]
    
    # 3. Deposit funds
    resp_dep = client.post(f"/accounts/{account_id}/deposit", json={"amount": 1000.50, "description": "Salary"}, headers=headers)
    assert resp_dep.status_code == 200
    assert float(resp_dep.json()["amount"]) == 1000.50

    # 4. Withdraw funds
    resp_wit = client.post(f"/accounts/{account_id}/withdraw", json={"amount": 200.00, "description": "ATM"}, headers=headers)
    assert resp_wit.status_code == 200

    # 5. Get Summary
    resp_sum = client.get(f"/customers/{customer_id}/summary", headers=headers)
    assert resp_sum.status_code == 200
    summary = resp_sum.json()
    assert float(summary["total_balance"]) == 800.50
    assert len(summary["accounts"]) == 1
