"""Auth routes: register, login, me, logout."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.limiter import auth_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.models.logs import AuditLog
from app.models.user import User, UserRole
from app.schemas.auth import LoginIn, MessageOut, RegisterIn, TokenOut, UserOut

router = APIRouter()


def _audit(db: Session, user_id: int | None, action: str, **meta) -> None:
    db.add(AuditLog(user_id=user_id, action=action, metadata_json=meta or None))


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
@auth_limit
def register(request: Request, payload: RegisterIn, db: Session = Depends(get_db)) -> UserOut:
    exists = (
        db.query(User)
        .filter(or_(User.email == payload.email, User.username == payload.username))
        .first()
    )
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already registered",
        )

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
        role=UserRole.user,
        is_active=True,
    )
    db.add(user)
    db.flush()
    _audit(db, user.id, "user.register")
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenOut)
@auth_limit
def login(request: Request, payload: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = (
        db.query(User)
        .filter(or_(User.email == payload.email_or_username, User.username == payload.email_or_username))
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    token = create_access_token(subject=user.id, role=user.role.value)
    _audit(db, user.id, "user.login")
    db.commit()
    return TokenOut(access_token=token, expires_in_min=settings.JWT_EXPIRE_MIN)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.post("/logout", response_model=MessageOut)
def logout(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> MessageOut:
    # Stateless JWT; client just drops the token. We log the event for audit.
    _audit(db, user.id, "user.logout")
    db.commit()
    return MessageOut(message="logged out")
