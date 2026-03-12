"""Pydantic schemas for Bill and BillItem."""

from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import date, time, datetime
from decimal import Decimal


# ── Bill Item Schemas ──

class BillItemBase(BaseModel):
    item_name: str
    quantity: Optional[float] = 1.0
    unit_price: Optional[float] = 0.0
    total_price: Optional[float] = 0.0
    category_tag: Optional[str] = None
    brand: Optional[str] = None


class BillItemCreate(BillItemBase):
    pass


class BillItemResponse(BillItemBase):
    id: int

    model_config = {"from_attributes": True}


# ── Bill Schemas ──

class BillBase(BaseModel):
    store_name: Optional[str] = None
    store_address: Optional[str] = None
    bill_date: Optional[date] = None
    bill_time: Optional[time] = None
    payment_method: Optional[str] = None
    subtotal: Optional[float] = 0.0
    tax_amount: Optional[float] = 0.0
    discount: Optional[float] = 0.0
    total_amount: Optional[float] = 0.0
    gst_breakdown: Optional[dict] = None
    category_id: Optional[int] = None


class BillConfirm(BillBase):
    """Schema for confirming/editing extracted data before saving."""
    items: List[BillItemCreate] = []
    raw_ocr_text: Optional[str] = None
    ai_structured: Optional[dict] = None
    ai_warnings: Optional[List[str]] = None
    pdf_path: Optional[str] = None
    geolocation: Optional[dict] = None


class BillResponse(BillBase):
    id: int
    store_id: Optional[int] = None
    raw_ocr_text: Optional[str] = None
    ai_structured: Optional[dict] = None
    ai_warnings: Optional[list] = None
    pdf_path: Optional[str] = None
    upload_timestamp: datetime
    geolocation: Optional[dict] = None
    items: List[BillItemResponse] = []
    category_name: Optional[str] = None
    store_display_name: Optional[str] = None

    model_config = {"from_attributes": True}


class BillListResponse(BaseModel):
    bills: List[BillResponse]
    total: int
    page: int
    page_size: int


# ── OCR Extraction Response ──

class OCRExtractionResponse(BaseModel):
    raw_ocr_text: str
    extracted_data: dict
    warnings: List[str] = []
    confidence: float = 0.0
    pdf_path: Optional[str] = None
    extraction_method: Optional[str] = "ocr"
