from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin
from app.crud import analytics

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])

@router.get("/category-sales", dependencies=[Depends(require_admin)])
def get_category_sales_analytics(
    min_revenue: float = Query(0.0, ge=0.0, description="Filter categories with total sales revenue greater than or equal to this value"),
    db: Session = Depends(get_db)
):
    """
    Generate an advanced analytics report of product sales grouped by category.
    Includes products sold counts, total quantity sold, total revenue, and average product price.
    Filtable by minimum revenue via HAVING clause (Admin only).
    """
    return analytics.get_category_sales_report(db=db, min_revenue=min_revenue)
