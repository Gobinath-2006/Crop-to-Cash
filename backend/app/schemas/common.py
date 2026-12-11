from datetime import datetime
from typing import Generic, TypeVar
import uuid

from pydantic import BaseModel, ConfigDict


T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class MessageResponse(BaseModel):
    message: str
    message_ta: str | None = None


class UserSummary(ORMModel):
    id: uuid.UUID
    phone: str
    role: str
    is_active: bool
    is_verified: bool
    is_demo: bool
    created_at: datetime
