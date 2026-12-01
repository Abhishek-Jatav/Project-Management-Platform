"""Authentication dependency: resolves the current user from a validated JWT."""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import Unauthorized
from app.core.security import decode_access_token
from app.models import User
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise Unauthorized("Not authenticated.")
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise Unauthorized("Invalid or expired token.")
    user = UserRepository(db).get(user_id)
    if user is None:
        raise Unauthorized("Invalid or expired token.")
    return user
