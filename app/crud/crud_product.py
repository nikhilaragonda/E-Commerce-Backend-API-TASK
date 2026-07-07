from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models import Product, Category
from app.core.exceptions import NotFoundException, BadRequestException

def get_product(db: Session, product_id: int) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise NotFoundException("Product not found")
    return product

def list_products(
    db: Session,
    page: int = 1,
    size: int = 10,
    search: Optional[str] = None,
    category_id: Optional[int] = None
) -> Tuple[int, List[Product]]:
    query = db.query(Product)
    
    if category_id:
        query = query.join(Product.categories).filter(Category.id == category_id)
        
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%")
            )
        )
        
    total = query.count()
    products = query.offset((page - 1) * size).limit(size).all()
    return total, products

def create_product(
    db: Session,
    name: str,
    price: float,
    inventory_count: int,
    description: Optional[str] = None,
    category_ids: List[int] = [],
    image_url: Optional[str] = None
) -> Product:
    existing = db.query(Product).filter(Product.name == name).first()
    if existing:
        raise BadRequestException("Product name already exists")
        
    # Fetch categories
    categories = []
    if category_ids:
        categories = db.query(Category).filter(Category.id.in_(category_ids)).all()
        if len(categories) != len(category_ids):
            raise BadRequestException("One or more category IDs are invalid")
            
    db_product = Product(
        name=name,
        description=description,
        price=price,
        inventory_count=inventory_count,
        image_url=image_url,
        categories=categories
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

def update_product(
    db: Session,
    product_id: int,
    name: Optional[str] = None,
    price: Optional[float] = None,
    inventory_count: Optional[int] = None,
    description: Optional[str] = None,
    category_ids: Optional[List[int]] = None,
    image_url: Optional[str] = None
) -> Product:
    db_product = get_product(db, product_id)
    
    if name:
        existing = db.query(Product).filter(Product.name == name, Product.id != product_id).first()
        if existing:
            raise BadRequestException("Another product with this name already exists")
        db_product.name = name
        
    if price is not None:
        db_product.price = price
        
    if inventory_count is not None:
        db_product.inventory_count = inventory_count
        
    if description is not None:
        db_product.description = description
        
    if image_url is not None:
        db_product.image_url = image_url
        
    if category_ids is not None:
        categories = db.query(Category).filter(Category.id.in_(category_ids)).all()
        if len(categories) != len(category_ids):
            raise BadRequestException("One or more category IDs are invalid")
        db_product.categories = categories
        
    db.commit()
    db.refresh(db_product)
    return db_product

def delete_product(db: Session, product_id: int) -> Product:
    db_product = get_product(db, product_id)
    db.delete(db_product)
    db.commit()
    return db_product
