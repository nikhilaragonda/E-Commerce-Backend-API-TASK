from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

class AppException(Exception):
    """Base exception for all application-level errors"""
    def __init__(self, status_code: int, code: str, message: str, details: any = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)

class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found", details: any = None):
        super().__init__(status_code=404, code="NOT_FOUND", message=message, details=details)

class BadRequestException(AppException):
    def __init__(self, message: str = "Bad request", details: any = None):
        super().__init__(status_code=400, code="BAD_REQUEST", message=message, details=details)

class AuthenticationException(AppException):
    def __init__(self, message: str = "Authentication failed", details: any = None):
        super().__init__(status_code=401, code="UNAUTHORIZED", message=message, details=details)

class ForbiddenException(AppException):
    def __init__(self, message: str = "Permission denied", details: any = None):
        super().__init__(status_code=403, code="FORBIDDEN", message=message, details=details)

async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details
            }
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join([str(x) for x in error.get("loc", [])[1:]]), # Skip first element like 'body', 'query'
            "msg": error.get("msg"),
            "type": error.get("type")
        })
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Input validation failed",
                "details": errors
            }
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                "details": str(exc)
            }
        }
    )
