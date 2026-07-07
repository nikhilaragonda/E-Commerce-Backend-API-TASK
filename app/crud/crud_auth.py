from sqlalchemy.orm import Session
from app.models import User
from app.schemas import UserCreate
from app.core.security import get_password_hash, verify_password
from app.core.exceptions import BadRequestException, AuthenticationException

def register_user(db: Session, user_in: UserCreate) -> User:
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        if existing_user.is_deleted:
            raise BadRequestException("Account has been deactivated. Please contact administrator.")
        raise BadRequestException("Email already registered")
    
    hashed_password = get_password_hash(user_in.password)
    
    # Bootstrap rule: if this is the first user in the DB, make them an admin
    total_users = db.query(User).count()
    role = "admin" if total_users == 0 else "user"
    
    db_user = User(
        email=user_in.email,
        hashed_password=hashed_password,
        full_name=user_in.full_name,
        role=role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user or user.is_deleted:
        raise AuthenticationException("Invalid email or password")
    
    if not verify_password(password, user.hashed_password):
        raise AuthenticationException("Invalid email or password")
        
    return user
