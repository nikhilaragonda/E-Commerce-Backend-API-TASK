from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user
)
from app.core.exceptions import AuthenticationException
from app.schemas import Token, UserCreate, UserOut, RefreshTokenRequest
from app.crud.crud_auth import register_user, authenticate_user
from app.models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Registers a new user. The very first user will be registered as an Admin.
    """
    return register_user(db=db, user_in=user_in)

@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Standard OAuth2 Login. Accepts form parameters 'username' (which is the email) and 'password'.
    This enables the 'Authorize' lock icon in Swagger documentation.
    """
    user = authenticate_user(db=db, email=form_data.username, password=form_data.password)
    
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@router.post("/refresh", response_model=Token)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    """
    Refresh access token using a valid refresh token.
    """
    token_payload = decode_token(payload.refresh_token)
    token_type = token_payload.get("type")
    
    if token_type != "refresh":
        raise AuthenticationException("Invalid token type. Refresh token required.")
        
    user_id = token_payload.get("sub")
    if not user_id:
        raise AuthenticationException("Invalid token payload")
        
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or user.is_deleted:
        raise AuthenticationException("User not found or deactivated")
        
    new_access_token = create_access_token(subject=user.id)
    new_refresh_token = create_refresh_token(subject=user.id)
    
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }
