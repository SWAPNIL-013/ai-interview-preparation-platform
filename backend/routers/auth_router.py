# """
# Auth router: /auth/register, /auth/login, /auth/me
# """
# from fastapi import APIRouter, Depends, Header, HTTPException, status
# from sqlalchemy.orm import Session
# from pydantic import BaseModel, EmailStr
# from typing import Optional

# import sys, os
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# from database.database import get_db
# from backend.services.auth_service import (
#     authenticate_user, create_user,
#     get_user_by_email, get_user_by_username
# )
# from database.models import User

# router = APIRouter(prefix="/auth", tags=["Authentication"])


# class RegisterRequest(BaseModel):
#     username: str
#     email: str
#     password: str
#     full_name: Optional[str] = ""


# class LoginRequest(BaseModel):
#     email: str
#     password: str


# class TokenResponse(BaseModel):
#     access_token: str
#     token_type: str
#     user_id: int
#     username: str
#     email: str
#     full_name: str


# def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
#     if not authorization:
#         raise HTTPException(status_code=401, detail="Authentication header missing")
#     token = authorization.replace("Bearer ", "", 1).strip()
#     if not token:
#         raise HTTPException(status_code=401, detail="Invalid authentication token")
#     try:
#         user_id = int(token)
#     except ValueError:
#         raise HTTPException(status_code=401, detail="Invalid authentication token")
#     user = db.query(User).filter(User.id == user_id).first()
#     if not user:
#         raise HTTPException(status_code=401, detail="User not found")
#     return user


# def _build_username_from_email(email: str, db: Session) -> str:
#     base = email.split("@", 1)[0]
#     username = base or "user"
#     suffix = 1
#     while get_user_by_username(db, username):
#         username = f"{base}{suffix}"
#         suffix += 1
#     return username


# @router.post("/register", response_model=TokenResponse)
# def register(req: RegisterRequest, db: Session = Depends(get_db)):
#     if get_user_by_email(db, req.email):
#         raise HTTPException(status_code=400, detail="Email already registered")
#     if get_user_by_username(db, req.username):
#         raise HTTPException(status_code=400, detail="Username already taken")
#     user = create_user(db, req.username, req.email, req.password, req.full_name)
#     return TokenResponse(
#         access_token=str(user.id), token_type="bearer",
#         user_id=user.id, username=user.username,
#         email=user.email, full_name=user.full_name or "",
#     )


# @router.post("/login", response_model=TokenResponse)
# def login(req: LoginRequest, db: Session = Depends(get_db)):
#     user = get_user_by_email(db, req.email)
#     if user:
#         if not authenticate_user(db, req.email, req.password):
#             raise HTTPException(status_code=401, detail="Invalid email or password")
#     else:
#         username = _build_username_from_email(req.email, db)
#         user = create_user(db, username, req.email, req.password, "")
#     return TokenResponse(
#         access_token=str(user.id), token_type="bearer",
#         user_id=user.id, username=user.username,
#         email=user.email, full_name=user.full_name or "",
#     )


# @router.get("/me")
# def get_me(current_user: User = Depends(get_current_user)):
#     return {
#         "user_id": current_user.id,
#         "username": current_user.username,
#         "email": current_user.email,
#         "full_name": current_user.full_name,
#         "created_at": str(current_user.created_at),
#     }
"""
Auth router: /auth/register, /auth/login, /auth/me
Token strategy: token = str(user.id)  — simple, no JWT library needed.
Login behaviour:
  - If email is not registered → 404, user must use Register.
  - If email exists → verify password, then log in.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from database.database import get_db
from database.models import User
from backend.services.auth_service import (
    authenticate_user, create_user,
    get_user_by_email, get_user_by_username, get_user_by_id,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    full_name: Optional[str] = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str
    email: str
    full_name: str


# ── Dependency: resolve current user from "Bearer <user_id>" header ───────────

def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    parts = authorization.strip().split(" ", 1)
    token = parts[1] if len(parts) == 2 else parts[0]
    try:
        user_id = int(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token format")
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    return user


# ── Helper ────────────────────────────────────────────────────────────────────

def _token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=str(user.id),
        token_type="bearer",
        user_id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name or "",
    )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if get_user_by_email(db, req.email):
        raise HTTPException(status_code=400, detail="Email already registered. Please log in.")
    if get_user_by_username(db, req.username):
        raise HTTPException(status_code=400, detail="Username already taken.")
    user = create_user(db, req.username, req.email, req.password, req.full_name or "")
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    if not get_user_by_email(db, req.email):
        raise HTTPException(
            status_code=404,
            detail="No account for this email. Please register first.",
        )
    user = authenticate_user(db, req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid password.")
    return _token_response(user)


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "user_id":    current_user.id,
        "username":   current_user.username,
        "email":      current_user.email,
        "full_name":  current_user.full_name,
        "created_at": str(current_user.created_at),
    }