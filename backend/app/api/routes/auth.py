from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.user import MessageOut, TokenOut, UserLogin, UserOut, UserRegister
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Session = Depends(get_db)):
    return AuthService(db).register(data)


@router.post("/login", response_model=TokenOut)
def login(data: UserLogin, db: Session = Depends(get_db)):
    return TokenOut(access_token=AuthService(db).login(data))


@router.post("/logout", response_model=MessageOut)
def logout(_: User = Depends(get_current_user)):
    """Acknowledgement only. Stateless JWTs are not revoked server-side; the client discards the token."""
    return MessageOut(detail="Logged out. Discard the access token on the client.")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
