"""Pydantic schemas for Store."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class StoreBase(BaseModel):
    name: str
    address: Optional[str] = None
    category_id: Optional[int] = None


class StoreCreate(StoreBase):
    pass


class StoreUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    category_id: Optional[int] = None


class StoreResponse(StoreBase):
    id: int
    is_suggested: bool
    created_at: datetime
    category_name: Optional[str] = None
    bill_count: int = 0
    last_visit: Optional[datetime] = None

    model_config = {"from_attributes": True}
