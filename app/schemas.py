from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, condecimal, conint

# --- JWT Token Schemas ---
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None
    type: Optional[str] = None

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# --- User Schemas ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters")
    full_name: str = Field(..., min_length=1, description="Full name cannot be empty")

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=6)
    full_name: Optional[str] = None
    role: Optional[str] = None # admin or user

class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_deleted: bool
    deleted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserListOut(BaseModel):
    total: int
    page: int
    size: int
    users: List[UserOut]

# --- Category Schemas ---
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: Optional[str] = None

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class CategoryOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True

# --- Product Schemas ---
class ProductOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    inventory_count: int
    image_url: Optional[str] = None
    categories: List[CategoryOut] = []

    class Config:
        from_attributes = True

class ProductListOut(BaseModel):
    total: int
    page: int
    size: int
    products: List[ProductOut]

# --- Order Schemas ---
class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0, description="Quantity must be greater than 0")

class OrderCreate(BaseModel):
    items: List[OrderItemCreate] = Field(..., min_items=1, description="Order must contain at least one item")

class OrderItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True

class OrderOut(BaseModel):
    id: int
    user_id: int
    status: str
    total_amount: float
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut]

    class Config:
        from_attributes = True

class OrderUpdate(BaseModel):
    status: str # pending, completed, cancelled
