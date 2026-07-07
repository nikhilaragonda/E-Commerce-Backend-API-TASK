from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin, require_any_user
from app.schemas import OrderCreate, OrderOut, OrderUpdate
from app.crud import crud_order
from app.models import User

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.post("/", response_model=OrderOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_any_user)])
def place_new_order(
    order_in: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Place a new order. Checks stock and deducts product inventory in a transaction.
    """
    return crud_order.create_order(db=db, user_id=current_user.id, items_data=order_in.items)

@router.get("/history", response_model=List[OrderOut], dependencies=[Depends(require_any_user)])
def get_order_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get order history for the currently authenticated user.
    """
    return crud_order.list_user_orders(db=db, user_id=current_user.id)

@router.get("/", response_model=List[OrderOut], dependencies=[Depends(require_admin)])
def list_all_system_orders(db: Session = Depends(get_db)):
    """
    List all orders in the system (Admin only).
    """
    return crud_order.list_all_orders(db=db)

@router.get("/{order_id}", response_model=OrderOut, dependencies=[Depends(require_any_user)])
def get_order_details(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get details of a specific order. Users can only view their own orders; Admins can view any order.
    """
    is_admin = current_user.role == "admin"
    return crud_order.get_order(db=db, order_id=order_id, user_id=current_user.id, is_admin=is_admin)

@router.post("/{order_id}/cancel", response_model=OrderOut, dependencies=[Depends(require_any_user)])
def cancel_existing_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Cancel an order. Restores inventory counts. Users can only cancel their own orders; Admins can cancel any order.
    """
    is_admin = current_user.role == "admin"
    return crud_order.cancel_order(db=db, order_id=order_id, user_id=current_user.id, is_admin=is_admin)

@router.put("/{order_id}/status", response_model=OrderOut, dependencies=[Depends(require_admin)])
def update_existing_order_status(
    order_id: int,
    status_update: OrderUpdate,
    db: Session = Depends(get_db)
):
    """
    Update the status of an order (Admin only).
    """
    return crud_order.update_order_status(db=db, order_id=order_id, status=status_update.status)
