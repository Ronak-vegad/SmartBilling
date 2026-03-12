"""Pydantic schemas for Category."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CategoryBase(BaseModel):
    name: str
    icon: Optional[str] = "📄"
    color: Optional[str] = "#6366f1"


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None


class CategoryResponse(CategoryBase):
    id: int
    is_default: bool
    created_at: datetime
    bill_count: int = 0
    total_spent: float = 0.0

    model_config = {"from_attributes": True}
