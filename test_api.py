import os
import shutil
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.models import User, Product, Category, Order, OrderItem
from app.core.config import settings

# Use a separate test database
TEST_DATABASE_URL = "sqlite:///./test_app.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def setup_db():
    # Delete database and upload files if exist to start clean
    if os.path.exists("./test_app.db"):
        os.remove("./test_app.db")
    if os.path.exists(settings.UPLOAD_DIR):
        shutil.rmtree(settings.UPLOAD_DIR)
        
    Base.metadata.create_all(bind=engine)

def test_full_application_flow():
    setup_db()
    print("\n--- Starting E-Commerce API Integration Tests ---")
    
    # 1. JWT Authentication - Registration
    print("Testing User Registration...")
    # First user should become Admin
    admin_reg_res = client.post("/api/v1/auth/register", json={
        "email": "admin@ecommerce.com",
        "password": "adminpassword123",
        "full_name": "Admin User"
    })
    assert admin_reg_res.status_code == 201, f"Admin reg failed: {admin_reg_res.text}"
    admin_data = admin_reg_res.json()
    assert admin_data["role"] == "admin"
    print("[OK] Admin registered successfully")
    
    # Second user should be standard User
    user_reg_res = client.post("/api/v1/auth/register", json={
        "email": "user@ecommerce.com",
        "password": "userpassword123",
        "full_name": "Regular Customer"
    })
    assert user_reg_res.status_code == 201, f"User reg failed: {user_reg_res.text}"
    user_data = user_reg_res.json()
    assert user_data["role"] == "user"
    print("[OK] Standard User registered successfully")
    
    # Duplicate email check
    dup_reg_res = client.post("/api/v1/auth/register", json={
        "email": "user@ecommerce.com",
        "password": "anotherpassword",
        "full_name": "Dup User"
    })
    assert dup_reg_res.status_code == 400
    assert "already registered" in dup_reg_res.json()["error"]["message"]
    print("[OK] Duplicate registration constraint working")

    # 2. JWT Authentication - Login
    print("Testing Login & Token generation...")
    admin_login_res = client.post("/api/v1/auth/login", data={
        "username": "admin@ecommerce.com",
        "password": "adminpassword123"
    })
    assert admin_login_res.status_code == 200
    admin_tokens = admin_login_res.json()
    assert "access_token" in admin_tokens
    assert "refresh_token" in admin_tokens
    admin_headers = {"Authorization": f"Bearer {admin_tokens['access_token']}"}
    print("[OK] Admin Login successful")
    
    user_login_res = client.post("/api/v1/auth/login", data={
        "username": "user@ecommerce.com",
        "password": "userpassword123"
    })
    assert user_login_res.status_code == 200
    user_tokens = user_login_res.json()
    user_headers = {"Authorization": f"Bearer {user_tokens['access_token']}"}
    print("[OK] Standard User Login successful")
    
    # 3. JWT Authentication - Refresh Token
    print("Testing Token Refresh...")
    refresh_res = client.post("/api/v1/auth/refresh", json={
        "refresh_token": user_tokens["refresh_token"]
    })
    assert refresh_res.status_code == 200
    refreshed_tokens = refresh_res.json()
    assert refreshed_tokens["access_token"] != user_tokens["access_token"]
    user_headers = {"Authorization": f"Bearer {refreshed_tokens['access_token']}"}
    print("[OK] Token Refresh successful")
    
    # 4. Role-Based Authorization Guards
    print("Testing Role-Based Authorization...")
    # Standard user trying to list all users (should be forbidden)
    forbidden_res = client.get("/api/v1/users/", headers=user_headers)
    assert forbidden_res.status_code == 403
    assert "Insufficient permissions" in forbidden_res.json()["error"]["message"]
    
    # Admin listing users (should succeed)
    authorized_res = client.get("/api/v1/users/", headers=admin_headers)
    assert authorized_res.status_code == 200
    assert authorized_res.json()["total"] == 2
    print("[OK] Role authorization guards working")
    
    # 5. User CRUD, Pagination, Search, Sorting, Filtering
    print("Testing User CRUD & Querying...")
    # Add a third user to test sorting/search
    client.post("/api/v1/auth/register", json={
        "email": "search_test@ecommerce.com",
        "password": "testpassword",
        "full_name": "Test Search Name"
    })
    
    # Search
    search_res = client.get("/api/v1/users/?search=Search", headers=admin_headers)
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["users"][0]["email"] == "search_test@ecommerce.com"
    
    # Filtering by role
    filter_res = client.get("/api/v1/users/?role=admin", headers=admin_headers)
    assert filter_res.status_code == 200
    assert filter_res.json()["total"] == 1
    assert filter_res.json()["users"][0]["email"] == "admin@ecommerce.com"
    
    # Sorting descending by email
    sort_res = client.get("/api/v1/users/?sort_by=email&sort_dir=desc", headers=admin_headers)
    assert sort_res.status_code == 200
    emails = [u["email"] for u in sort_res.json()["users"]]
    assert emails == sorted(emails, reverse=True)
    print("[OK] User search, filtering, and sorting working")

    # Soft Delete & Restore
    target_user_id = search_res.json()["users"][0]["id"]
    print(f"Testing User Soft Delete for User ID: {target_user_id}...")
    
    delete_res = client.delete(f"/api/v1/users/{target_user_id}", headers=admin_headers)
    assert delete_res.status_code == 200
    assert delete_res.json()["is_deleted"] is True
    assert delete_res.json()["deleted_at"] is not None
    
    # Retrieve should exclude soft deleted by default
    exclude_res = client.get("/api/v1/users/?is_deleted=false", headers=admin_headers)
    deleted_emails = [u["email"] for u in exclude_res.json()["users"]]
    assert "search_test@ecommerce.com" not in deleted_emails
    
    # Include soft deleted
    include_res = client.get("/api/v1/users/?is_deleted=true", headers=admin_headers)
    assert any(u["id"] == target_user_id for u in include_res.json()["users"])
    
    # Try to login deleted user (should fail)
    del_login_res = client.post("/api/v1/auth/login", data={
        "username": "search_test@ecommerce.com",
        "password": "testpassword"
    })
    assert del_login_res.status_code == 401
    
    # Restore User
    restore_res = client.post(f"/api/v1/users/{target_user_id}/restore", headers=admin_headers)
    assert restore_res.status_code == 200
    assert restore_res.json()["is_deleted"] is False
    assert restore_res.json()["deleted_at"] is None
    print("[OK] Soft delete and restore flows working")
    
    # 6. Category CRUD
    print("Testing Category CRUD...")
    cat1_res = client.post("/api/v1/categories/", headers=admin_headers, json={
        "name": "Electronics",
        "description": "Gadgets, laptops, phones"
    })
    assert cat1_res.status_code == 201
    cat1_id = cat1_res.json()["id"]
    
    cat2_res = client.post("/api/v1/categories/", headers=admin_headers, json={
        "name": "Books",
        "description": "Technical manuals, novels"
    })
    assert cat2_res.status_code == 201
    cat2_id = cat2_res.json()["id"]
    print("[OK] Categories created")
    
    # 7. Product CRUD & Image Upload Simulation
    print("Testing Product CRUD with image upload...")
    # Create fake image payload
    image_content = b"fake image content"
    files = {"image": ("test_phone.png", image_content, "image/png")}
    form_data = {
        "name": "Superphone X",
        "price": "999.99",
        "inventory_count": "5",
        "description": "Next-gen smartphone",
        "category_ids": f"{cat1_id}" # Add to Electronics
    }
    
    product1_res = client.post("/api/v1/products/", headers=admin_headers, data=form_data, files=files)
    assert product1_res.status_code == 201, f"Product creation failed: {product1_res.text}"
    p1 = product1_res.json()
    assert p1["name"] == "Superphone X"
    assert p1["price"] == 999.99
    assert p1["image_url"].startswith("/static/uploads/")
    assert len(p1["categories"]) == 1
    assert p1["categories"][0]["name"] == "Electronics"
    p1_id = p1["id"]
    print("[OK] Product created with image file successfully")
    
    # Create another product (Python Cookbook, in both Electronics and Books)
    files2 = {"image": ("book.png", image_content, "image/png")}
    form_data2 = {
        "name": "FastAPI Cookbook",
        "price": "49.99",
        "inventory_count": "20",
        "description": "Learn FastAPI & SQLAlchemy",
        "category_ids": f"{cat1_id},{cat2_id}" # Multi categories Many-to-Many
    }
    product2_res = client.post("/api/v1/products/", headers=admin_headers, data=form_data2, files=files2)
    assert product2_res.status_code == 201
    p2 = product2_res.json()
    assert len(p2["categories"]) == 2
    p2_id = p2["id"]
    print("[OK] Many-to-Many relationships working between Products & Categories")
    
    # 8. Order Management & Transactions (With proper inventory checks)
    print("Testing Order Creation (Success scenario)...")
    order1_res = client.post("/api/v1/orders/", headers=user_headers, json={
        "items": [
            {"product_id": p1_id, "quantity": 2}, # superphone x (5 available -> will become 3)
            {"product_id": p2_id, "quantity": 1}  # fastapi cookbook (20 available -> will become 19)
        ]
    })
    assert order1_res.status_code == 201, f"Order placement failed: {order1_res.text}"
    o1 = order1_res.json()
    assert o1["status"] == "pending"
    assert o1["total_amount"] == (999.99 * 2) + (49.99 * 1)
    o1_id = o1["id"]
    
    # Check inventory updated
    p1_check = client.get(f"/api/v1/products/{p1_id}", headers=user_headers).json()
    assert p1_check["inventory_count"] == 3
    print("[OK] Inventory deducted correctly and order created successfully")
    
    # 9. Database Transaction Rollback Handling (Failure scenario)
    print("Testing Transaction Rollback on stock insufficiency...")
    # Attempting to order 5 Superphones when only 3 are left
    order2_res = client.post("/api/v1/orders/", headers=user_headers, json={
        "items": [
            {"product_id": p2_id, "quantity": 1}, # Valid quantity (stock: 19 -> 18)
            {"product_id": p1_id, "quantity": 5}  # Invalid quantity (stock: 3)
        ]
    })
    assert order2_res.status_code == 400
    assert "Insufficient stock" in order2_res.json()["error"]["message"]
    
    # Verify rollback: Product 2 stock must NOT be decremented (must still be 19)
    p2_check = client.get(f"/api/v1/products/{p2_id}", headers=user_headers).json()
    assert p2_check["inventory_count"] == 19
    print("[OK] Database transaction rolled back correctly, inventory preserved")
    
    # 10. Order Cancellation & Inventory Restoration
    print("Testing Order Cancellation...")
    cancel_res = client.post(f"/api/v1/orders/{o1_id}/cancel", headers=user_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"
    
    # Verify stock is restored
    p1_check = client.get(f"/api/v1/products/{p1_id}", headers=user_headers).json()
    assert p1_check["inventory_count"] == 5
    p2_check = client.get(f"/api/v1/products/{p2_id}", headers=user_headers).json()
    assert p2_check["inventory_count"] == 20
    print("[OK] Order cancelled successfully. Product stock restored.")
    
    # 11. Advanced SQL Report Query (JOIN, GROUP BY, HAVING, CTEs)
    # Re-order so report has data
    client.post("/api/v1/orders/", headers=user_headers, json={
        "items": [
            {"product_id": p1_id, "quantity": 1}, # Superphone (999.99)
            {"product_id": p2_id, "quantity": 2}  # FastAPI Cookbook (99.98)
        ]
    })
    print("Testing Advanced SQL Category Sales Report...")
    report_res = client.get("/api/v1/reports/category-sales?min_revenue=100.0", headers=admin_headers)
    assert report_res.status_code == 200, f"Report failed: {report_res.text}"
    report_data = report_res.json()
    print("REPORT DATA (min_revenue=100):", report_data)
    
    # Electronics should have Superphone and Cookbook ($999.99 + $99.98 = $1099.97 revenue)
    # Books should have Cookbook ($99.98 revenue) - but it is filtered out by min_revenue=100.0!
    assert len(report_data) == 1
    assert report_data[0]["category_name"] == "Electronics"
    assert report_data[0]["total_revenue"] == 1099.97
    assert report_data[0]["distinct_products_sold"] == 2
    
    # Query with min_revenue = 0.0 to see both categories
    report_res2 = client.get("/api/v1/reports/category-sales?min_revenue=0.0", headers=admin_headers)
    report_data2 = report_res2.json()
    assert len(report_data2) == 2
    print("[OK] Advanced SQL Analytical Query (CTE, JOIN, GROUP BY, HAVING) functioning perfectly!")
    
    # 12. Centralized Exception Handling & Validation
    print("Testing Centralized Exceptions & Validation...")
    # Missing required fields
    invalid_res = client.post("/api/v1/auth/register", json={})
    assert invalid_res.status_code == 422
    err_body = invalid_res.json()
    assert err_body["success"] is False
    assert err_body["error"]["code"] == "VALIDATION_ERROR"
    print("[OK] Centralized validation error formatter working")
    
    print("\n--- ALL TESTS COMPLETED SUCCESSFULLY! ---")

if __name__ == "__main__":
    test_full_application_flow()
