"""Store database model."""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    address = Column(String(500))
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    is_suggested = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    category = relationship("Category", back_populates="stores", lazy="selectin")
    bills = relationship("Bill", back_populates="store", lazy="selectin")

    def __repr__(self):
        return f"<Store(id={self.id}, name='{self.name}')>"
