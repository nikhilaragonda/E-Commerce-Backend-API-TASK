from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin, require_any_user
from app.schemas import CategoryCreate, CategoryUpdate, CategoryOut
from app.crud import crud_category

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("/", response_model=List[CategoryOut], dependencies=[Depends(require_any_user)])
def get_categories(db: Session = Depends(get_db)):
    """
    List all categories.
    """
    return crud_category.list_categories(db=db)

@router.get("/{category_id}", response_model=CategoryOut, dependencies=[Depends(require_any_user)])
def get_category_details(category_id: int, db: Session = Depends(get_db)):
    """
    Get category details by ID.
    """
    return crud_category.get_category(db=db, category_id=category_id)

@router.post("/", response_model=CategoryOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_new_category(category_in: CategoryCreate, db: Session = Depends(get_db)):
    """
    Create a new category (Admin only).
    """
    return crud_category.create_category(db=db, category_in=category_in)

@router.put("/{category_id}", response_model=CategoryOut, dependencies=[Depends(require_admin)])
def update_existing_category(
    category_id: int,
    category_in: CategoryUpdate,
    db: Session = Depends(get_db)
):
    """
    Update category information (Admin only).
    """
    return crud_category.update_category(db=db, category_id=category_id, category_in=category_in)

@router.delete("/{category_id}", response_model=CategoryOut, dependencies=[Depends(require_admin)])
def delete_existing_category(category_id: int, db: Session = Depends(get_db)):
    """
    Delete a category (Admin only).
    """
    return crud_category.delete_category(db=db, category_id=category_id)
