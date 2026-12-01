import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.user import UserSummary


def _strip_required(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Must not be blank")
    return v


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)

    _name = field_validator("name")(_strip_required)


class ProjectUpdate(BaseModel):
    """Explicit update schema: owner_id and other fields cannot be mass-assigned."""
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str | None) -> str | None:
        return None if v is None else _strip_required(v)


class MemberAdd(BaseModel):
    """Add by `user_id` (documented contract) or by `email` (UI convenience). Exactly one."""
    user_id: uuid.UUID | None = None
    email: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def _exactly_one(self):
        if (self.user_id is None) == (self.email is None):
            raise ValueError("Provide exactly one of user_id or email")
        if self.email is not None:
            self.email = self.email.strip().lower()
        return self


class MemberOut(BaseModel):
    user: UserSummary
    added_at: datetime


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    description: str | None
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProjectDetail(ProjectOut):
    owner: UserSummary
    members: list[MemberOut]
    is_owner: bool
