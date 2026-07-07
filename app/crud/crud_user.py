from datetime import datetime
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc

from app.models import User
from app.schemas import UserUpdate
from app.core.security import get_password_hash
from app.core.exceptions import NotFoundException, BadRequestException

def get_user(db: Session, user_id: int) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException("User not found")
    return user

def list_users(
    db: Session,
    page: int = 1,
    size: int = 10,
    search: Optional[str] = None,
    sort_by: str = "id",
    sort_dir: str = "asc",
    role: Optional[str] = None,
    is_deleted: Optional[bool] = False
) -> Tuple[int, List[User]]:
    query = db.query(User)
    
    # Filter by soft delete status
    if is_deleted is not None:
        query = query.filter(User.is_deleted == is_deleted)
        
    # Filter by role
    if role:
        query = query.filter(User.role == role)
        
    # Case-insensitive partial matches for email/name
    if search:
        search_filter = or_(
            User.email.ilike(f"%{search}%"),
            User.full_name.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
        
    # Dynamic Sorting
    sort_column = getattr(User, sort_by, User.id)
    if sort_dir.lower() == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))
        
    # Execute Pagination
    total = query.count()
    users = query.offset((page - 1) * size).limit(size).all()
    
    return total, users

def update_user(db: Session, user_id: int, user_in: UserUpdate) -> User:
    db_user = get_user(db, user_id)
    
    update_data = user_in.model_dump(exclude_unset=True)
    if "password" in update_data and update_data["password"]:
        update_data["hashed_password"] = get_password_hash(update_data["password"])
        del update_data["password"]
        
    for field, value in update_data.items():
        setattr(db_user, field, value)
        
    db.commit()
    db.refresh(db_user)
    return db_user

def soft_delete_user(db: Session, user_id: int) -> User:
    db_user = get_user(db, user_id)
    if db_user.is_deleted:
        raise BadRequestException("User is already deleted")
        
    db_user.is_deleted = True
    db_user.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(db_user)
    return db_user

def restore_user(db: Session, user_id: int) -> User:
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise NotFoundException("User not found")
    if not db_user.is_deleted:
        raise BadRequestException("User is not soft-deleted")
        
    db_user.is_deleted = False
    db_user.deleted_at = None
    db.commit()
    db.refresh(db_user)
    return db_user
