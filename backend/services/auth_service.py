# """
# Authentication service: JWT tokens, password hashing, user management.
# """
# import sys, os
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# from typing import Optional
# from passlib.context import CryptContext
# from sqlalchemy.orm import Session

# from database.models import User

# pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


# def verify_password(plain_password: str, hashed_password: str) -> bool:
#     return pwd_context.verify(plain_password, hashed_password)


# def get_password_hash(password: str) -> str:
#     return pwd_context.hash(password)


# def get_user_by_email(db: Session, email: str) -> Optional[User]:
#     return db.query(User).filter(User.email == email).first()


# def get_user_by_username(db: Session, username: str) -> Optional[User]:
#     return db.query(User).filter(User.username == username).first()


# def create_user(db: Session, username: str, email: str, password: str, full_name: str = "") -> User:
#     hashed = get_password_hash(password)
#     user = User(username=username, email=email, hashed_password=hashed, full_name=full_name)
#     db.add(user)
#     db.commit()
#     db.refresh(user)
#     return user


# def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
#     user = get_user_by_email(db, email)
#     if not user:
#         return None
#     if not verify_password(password, user.hashed_password):
#         return None
#     return user


"""
Authentication service — plain password hashing with pbkdf2_sha256.
Token = str(user.id)  (simple, no JWT dependency).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from typing import Optional
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from database.models import User

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, username: str, email: str, password: str, full_name: str = "") -> User:
    user = User(
        username=username,
        email=email,
        hashed_password=get_password_hash(password),
        full_name=full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user