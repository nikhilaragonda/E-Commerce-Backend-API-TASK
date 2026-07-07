from typing import List
from sqlalchemy.orm import Session
from app.models import Category
from app.schemas import CategoryCreate, CategoryUpdate
from app.core.exceptions import NotFoundException, BadRequestException

def get_category(db: Session, category_id: int) -> Category:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise NotFoundException("Category not found")
    return category

def list_categories(db: Session) -> List[Category]:
    return db.query(Category).all()

def create_category(db: Session, category_in: CategoryCreate) -> Category:
    existing = db.query(Category).filter(Category.name == category_in.name).first()
    if existing:
        raise BadRequestException("Category name already exists")
        
    db_category = Category(
        name=category_in.name,
        description=category_in.description
    )
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category

def update_category(db: Session, category_id: int, category_in: CategoryUpdate) -> Category:
    db_category = get_category(db, category_id)
    
    if category_in.name:
        existing = db.query(Category).filter(Category.name == category_in.name, Category.id != category_id).first()
        if existing:
            raise BadRequestException("Another category with this name already exists")
            
    update_data = category_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_category, field, value)
        
    db.commit()
    db.refresh(db_category)
    return db_category

def delete_category(db: Session, category_id: int) -> Category:
    db_category = get_category(db, category_id)
    db.delete(db_category)
    db.commit()
    return db_category
