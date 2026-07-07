from typing import List, Tuple
from sqlalchemy.orm import Session
from app.models import Order, OrderItem, Product, OrderStatus
from app.core.exceptions import NotFoundException, BadRequestException

def get_order(db: Session, order_id: int, user_id: int, is_admin: bool = False) -> Order:
    query = db.query(Order).filter(Order.id == order_id)
    if not is_admin:
        query = query.filter(Order.user_id == user_id)
    order = query.first()
    if not order:
        raise NotFoundException("Order not found")
    return order

def list_user_orders(db: Session, user_id: int) -> List[Order]:
    return db.query(Order).filter(Order.user_id == user_id).order_by(Order.created_at.desc()).all()

def list_all_orders(db: Session) -> List[Order]:
    return db.query(Order).order_by(Order.created_at.desc()).all()

def create_order(db: Session, user_id: int, items_data: list) -> Order:
    """
    Creates an order in a transaction.
    Checks and decrements product inventory.
    Rolls back if inventory is insufficient.
    """
    # Start a transaction block via try-except on session modifications
    try:
        total_amount = 0
        order_items = []
        
        # Deduct stock and prepare order items
        for item in items_data:
            # Query product (select for update can be used here for locking in real DBs)
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if not product:
                raise NotFoundException(f"Product with ID {item.product_id} not found")
                
            if product.inventory_count < item.quantity:
                raise BadRequestException(
                    f"Insufficient stock for product '{product.name}'. "
                    f"Requested: {item.quantity}, Available: {product.inventory_count}"
                )
            
            # Deduct stock
            product.inventory_count -= item.quantity
            
            # Calculate pricing
            item_price = float(product.price)
            total_amount += item_price * item.quantity
            
            # Prepare OrderItem
            order_item = OrderItem(
                product_id=product.id,
                quantity=item.quantity,
                unit_price=item_price
            )
            order_items.append(order_item)
            
        # Create order
        new_order = Order(
            user_id=user_id,
            status=OrderStatus.PENDING,
            total_amount=total_amount,
            items=order_items
        )
        db.add(new_order)
        db.commit() # Commits all product stock updates and order creation atomically
        db.refresh(new_order)
        return new_order
        
    except Exception as e:
        db.rollback() # Rolls back all changes (product stock returns to original)
        raise e

def cancel_order(db: Session, order_id: int, user_id: int, is_admin: bool = False) -> Order:
    """
    Cancels an order. Restores inventory counts.
    """
    try:
        order = get_order(db, order_id, user_id, is_admin)
        
        if order.status == OrderStatus.CANCELLED:
            raise BadRequestException("Order is already cancelled")
        if order.status == OrderStatus.COMPLETED:
            raise BadRequestException("Cannot cancel a completed order")
            
        # Restore stock
        for item in order.items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                product.inventory_count += item.quantity
                
        order.status = OrderStatus.CANCELLED
        db.commit()
        db.refresh(order)
        return order
        
    except Exception as e:
        db.rollback()
        raise e

def update_order_status(db: Session, order_id: int, status: str) -> Order:
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise NotFoundException("Order not found")
            
        # If order was cancelled and is now set to something else, we need to handle inventory.
        # But for standard state transitions:
        if status not in [e.value for e in OrderStatus]:
            raise BadRequestException(f"Invalid order status: {status}")
            
        if order.status == OrderStatus.CANCELLED and status != OrderStatus.CANCELLED:
            # If changing from cancelled to pending/completed, we must re-deduct inventory
            for item in order.items:
                product = db.query(Product).filter(Product.id == item.product_id).first()
                if not product or product.inventory_count < item.quantity:
                    raise BadRequestException(f"Insufficient stock to re-open order for product '{product.name if product else item.product_id}'")
                product.inventory_count -= item.quantity
                
        elif order.status != OrderStatus.CANCELLED and status == OrderStatus.CANCELLED:
            # If changing from pending/completed to cancelled, restore stock
            for item in order.items:
                product = db.query(Product).filter(Product.id == item.product_id).first()
                if product:
                    product.inventory_count += item.quantity
                    
        order.status = OrderStatus(status)
        db.commit()
        db.refresh(order)
        return order
    except Exception as e:
        db.rollback()
        raise e
