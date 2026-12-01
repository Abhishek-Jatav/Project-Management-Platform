import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Unauthorized
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserLogin, UserRegister

logger = logging.getLogger("app.auth")


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, data: UserRegister) -> User:
        if self.users.get_by_email(data.email):
            raise Conflict("A user with this email already exists.")
        user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
        try:
            self.users.add(user)
            self.db.commit()
        except IntegrityError:  # concurrent duplicate registration
            self.db.rollback()
            raise Conflict("A user with this email already exists.")
        logger.info("user_registered user_id=%s", user.id)
        return user

    def login(self, data: UserLogin) -> str:
        user = self.users.get_by_email(data.email)
        # Always run one bcrypt verification so timing does not reveal account existence.
        valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
        if user is None or not valid:
            raise Unauthorized("Invalid email or password.")
        return create_access_token(user.id)
