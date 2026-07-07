from sqlalchemy.orm import Session
from sqlalchemy import text

def get_category_sales_report(db: Session, min_revenue: float = 0.0) -> list:
    """
    Executes an advanced SQL query to generate a category sales report.
    Uses CTEs, JOINs, GROUP BY, HAVING, and Aggregate functions.
    """
    query = text("""
        WITH ValidOrders AS (
            -- CTE 1: Filter out cancelled orders
            SELECT id, status 
            FROM orders 
            WHERE UPPER(status) != 'CANCELLED'
        ),
        ItemDetails AS (
            -- CTE 2: Calculate line totals for items in valid orders
            SELECT 
                oi.product_id, 
                oi.quantity, 
                oi.unit_price, 
                (oi.quantity * oi.unit_price) AS line_total
            FROM order_items oi
            INNER JOIN ValidOrders vo ON oi.order_id = vo.id
        )
        -- Main query: Aggregate item details by category
        SELECT 
            c.id AS category_id,
            c.name AS category_name,
            COUNT(DISTINCT id.product_id) AS distinct_products_sold,
            SUM(id.quantity) AS total_quantity_sold,
            SUM(id.line_total) AS total_revenue,
            ROUND(AVG(id.unit_price), 2) AS average_unit_price
        FROM categories c
        INNER JOIN product_category pc ON c.id = pc.category_id
        INNER JOIN ItemDetails id ON pc.product_id = id.product_id
        GROUP BY c.id, c.name
        HAVING SUM(id.line_total) >= :min_revenue
        ORDER BY total_revenue DESC
    """)
    
    result = db.execute(query, {"min_revenue": min_revenue})
    
    # Format result into a list of dictionaries
    report = []
    for row in result:
        report.append({
            "category_id": row.category_id,
            "category_name": row.category_name,
            "distinct_products_sold": row.distinct_products_sold,
            "total_quantity_sold": row.total_quantity_sold,
            "total_revenue": float(row.total_revenue) if row.total_revenue is not None else 0.0,
            "average_unit_price": float(row.average_unit_price) if row.average_unit_price is not None else 0.0
        })
    return report
