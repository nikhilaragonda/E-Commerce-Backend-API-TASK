from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin, require_any_user
from app.schemas import UserOut, UserUpdate, UserListOut
from app.crud import crud_user
from app.models import User

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)):
    """
    Get details of the currently authenticated user.
    """
    return current_user

@router.put("/me", response_model=UserOut)
def update_current_user(
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update profile details of the currently authenticated user.
    """
    # Prevent users from changing their own role to admin
    if user_in.role is not None:
        user_in.role = current_user.role
        
    return crud_user.update_user(db=db, user_id=current_user.id, user_in=user_in)

@router.get("/", response_model=UserListOut, dependencies=[Depends(require_admin)])
def list_all_users(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search term for email or full name"),
    sort_by: str = Query("id", description="Sort by user field (id, email, full_name, role, created_at)"),
    sort_dir: str = Query("asc", description="Sort direction (asc, desc)"),
    role: Optional[str] = Query(None, description="Filter by user role (admin, user)"),
    is_deleted: Optional[bool] = Query(False, description="Include soft deleted users if set to True"),
    db: Session = Depends(get_db)
):
    """
    List users with pagination, searching, sorting, and filtering (Admin only).
    """
    total, users = crud_user.list_users(
        db=db,
        page=page,
        size=size,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        role=role,
        is_deleted=is_deleted
    )
    return {
        "total": total,
        "page": page,
        "size": size,
        "users": users
    }

@router.get("/{user_id}", response_model=UserOut, dependencies=[Depends(require_admin)])
def get_user_details(user_id: int, db: Session = Depends(get_db)):
    """
    Get detailed information of a specific user by ID (Admin only).
    """
    return crud_user.get_user(db=db, user_id=user_id)

@router.put("/{user_id}", response_model=UserOut, dependencies=[Depends(require_admin)])
def update_user_by_admin(
    user_id: int,
    user_in: UserUpdate,
    db: Session = Depends(get_db)
):
    """
    Update details of a specific user by ID (Admin only).
    """
    return crud_user.update_user(db=db, user_id=user_id, user_in=user_in)

@router.delete("/{user_id}", response_model=UserOut, dependencies=[Depends(require_admin)])
def delete_user_soft(user_id: int, db: Session = Depends(get_db)):
    """
    Soft-delete a user by ID (Admin only).
    """
    return crud_user.soft_delete_user(db=db, user_id=user_id)

@router.post("/{user_id}/restore", response_model=UserOut, dependencies=[Depends(require_admin)])
def restore_user_deleted(user_id: int, db: Session = Depends(get_db)):
    """
    Restore a soft-deleted user by ID (Admin only).
    """
    return crud_user.restore_user(db=db, user_id=user_id)
