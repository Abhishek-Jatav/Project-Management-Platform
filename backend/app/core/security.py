"""Password hashing and JWT helpers."""
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
import jwt

from app.core.config import get_settings

# bcrypt only considers the first 72 bytes; longer passwords are rejected at the schema level.
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# Used to equalise timing when the e-mail is unknown.
DUMMY_HASH = hash_password("not-a-real-password")


def create_access_token(user_id: UUID) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=s.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, s.JWT_SECRET_KEY, algorithm=s.JWT_ALGORITHM)


def decode_access_token(token: str) -> UUID | None:
    """Return the user id if the token is valid (signature, expiry, claims); else None."""
    s = get_settings()
    try:
        payload = jwt.decode(
            token,
            s.JWT_SECRET_KEY,
            algorithms=[s.JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        return None
