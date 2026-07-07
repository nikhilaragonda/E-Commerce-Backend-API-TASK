import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Form, File, UploadFile, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import require_admin, require_any_user
from app.core.exceptions import BadRequestException
from app.schemas import ProductOut, ProductListOut
from app.crud import crud_product

router = APIRouter(prefix="/products", tags=["Products"])

def save_uploaded_file(image: UploadFile) -> str:
    """Helper to save uploaded file and return the saved path"""
    # Create upload directory if it does not exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    # Generate unique filename to avoid overwrites
    file_extension = os.path.splitext(image.filename)[1]
    filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    
    # Write file content
    with open(file_path, "wb") as f:
        f.write(image.file.read())
        
    return f"/static/uploads/{filename}"

@router.get("/", response_model=ProductListOut, dependencies=[Depends(require_any_user)])
def get_products(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    List products with pagination, search, and category filtering.
    """
    total, products = crud_product.list_products(
        db=db,
        page=page,
        size=size,
        search=search,
        category_id=category_id
    )
    return {
        "total": total,
        "page": page,
        "size": size,
        "products": products
    }

@router.get("/{product_id}", response_model=ProductOut, dependencies=[Depends(require_any_user)])
def get_product_details(product_id: int, db: Session = Depends(get_db)):
    """
    Get detailed information of a specific product.
    """
    return crud_product.get_product(db=db, product_id=product_id)

@router.post("/", response_model=ProductOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_new_product(
    name: str = Form(...),
    price: float = Form(...),
    inventory_count: int = Form(...),
    description: Optional[str] = Form(None),
    category_ids: Optional[str] = Form(None, description="Comma-separated category IDs, e.g., '1,2'"),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """
    Create a new product with image upload and category association (Admin only).
    """
    # Diagnostic logs to trace Postman parameters
    print("\n--- NEW PRODUCT REQUEST ---")
    print(f"name: {name!r}")
    print(f"price: {price!r}")
    print(f"inventory_count: {inventory_count!r}")
    print(f"description: {description!r}")
    print(f"category_ids: {category_ids!r}")
    print(f"image: {image!r}")
    print("---------------------------\n")

    # Parse category IDs
    ids_list = []
    if category_ids:
        try:
            ids_list = [int(x.strip()) for x in category_ids.split(",") if x.strip()]
        except ValueError:
            raise BadRequestException("category_ids must be a comma-separated list of integers")
            
    # Process image upload
    image_url = None
    if image and image.filename:
        image_url = save_uploaded_file(image)
        
    return crud_product.create_product(
        db=db,
        name=name,
        description=description,
        price=price,
        inventory_count=inventory_count,
        category_ids=ids_list,
        image_url=image_url
    )

@router.put("/{product_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def update_existing_product(
    product_id: int,
    name: Optional[str] = Form(None),
    price: Optional[float] = Form(None),
    inventory_count: Optional[int] = Form(None),
    description: Optional[str] = Form(None),
    category_ids: Optional[str] = Form(None, description="Comma-separated category IDs, e.g., '1,2'"),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """
    Update a product's details and/or upload a new image (Admin only).
    """
    # Parse category IDs if provided
    ids_list = None
    if category_ids is not None:
        try:
            ids_list = [int(x.strip()) for x in category_ids.split(",") if x.strip()]
        except ValueError:
            raise BadRequestException("category_ids must be a comma-separated list of integers")
            
    # Process image upload
    image_url = None
    if image and image.filename:
        image_url = save_uploaded_file(image)
        
    return crud_product.update_product(
        db=db,
        product_id=product_id,
        name=name,
        price=price,
        inventory_count=inventory_count,
        description=description,
        category_ids=ids_list,
        image_url=image_url
    )

@router.delete("/{product_id}", response_model=ProductOut, dependencies=[Depends(require_admin)])
def delete_existing_product(product_id: int, db: Session = Depends(get_db)):
    """
    Delete a product (Admin only).
    """
    return crud_product.delete_product(db=db, product_id=product_id)
