"""Bill and BillItem database models."""

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date, Time,
    ForeignKey, Numeric, Text, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Bill(Base):
    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    # Bill details
    store_name = Column(String(200))
    store_address = Column(String(500))
    bill_date = Column(Date, index=True)
    bill_time = Column(Time)
    payment_method = Column(String(50))

    # Financial
    subtotal = Column(Numeric(12, 2), default=0)
    tax_amount = Column(Numeric(12, 2), default=0)
    discount = Column(Numeric(12, 2), default=0)
    total_amount = Column(Numeric(12, 2), default=0, index=True)
    gst_breakdown = Column(JSON)

    # OCR & AI
    raw_ocr_text = Column(Text)
    ai_structured = Column(JSON)
    ai_warnings = Column(JSON)

    # Files
    pdf_path = Column(String(500))

    # Metadata
    upload_timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    geolocation = Column(JSON)

    # Relationships
    store = relationship("Store", back_populates="bills", lazy="selectin")
    category = relationship("Category", back_populates="bills", lazy="selectin")
    items = relationship("BillItem", back_populates="bill", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self):
        return f"<Bill(id={self.id}, store='{self.store_name}', total={self.total_amount})>"


class BillItem(Base):
    __tablename__ = "bill_items"

    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(Integer, ForeignKey("bills.id", ondelete="CASCADE"), nullable=False, index=True)

    item_name = Column(String(300), nullable=False, index=True)
    quantity = Column(Numeric(10, 3), default=1)
    unit_price = Column(Numeric(12, 2), default=0)
    total_price = Column(Numeric(12, 2), default=0)
    category_tag = Column(String(100))
    brand = Column(String(200))

    # Relationship
    bill = relationship("Bill", back_populates="items")

    def __repr__(self):
        return f"<BillItem(id={self.id}, name='{self.item_name}', price={self.total_price})>"
