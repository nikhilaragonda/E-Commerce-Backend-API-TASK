import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.database import engine, Base
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    validation_exception_handler,
    general_exception_handler
)
from app.routers import auth, users, categories, products, orders, reports

# Automatically build database tables on start (SQLite development convenience)
Base.metadata.create_all(bind=engine)

# Ensure folders for uploads exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Advanced FastAPI E-Commerce Backend API featuring JWT Authentication, Role-Based Guards, Soft Deletes, Transactions, and Advanced SQL Reporting.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Centralized Exception Handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Serve upload assets
app.mount("/static", StaticFiles(directory="static"), name="static")

# Register Api Routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(categories.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")
app.include_router(orders.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "message": "FastAPI E-Commerce Backend API Running"
    }
