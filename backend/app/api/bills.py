"""Bill API endpoints — upload, confirm, CRUD, reprocess, PDF download."""

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import date

from app.database import get_db
from app.schemas.bill import BillResponse, BillListResponse, BillConfirm, OCRExtractionResponse
from app.services.bill_service import bill_service

router = APIRouter(prefix="/api/bills", tags=["Bills"])


@router.post("/upload", response_model=OCRExtractionResponse)
async def upload_bill(file: UploadFile = File(...)):
    """
    Upload a bill image or PDF.
    Runs OCR + LLM extraction and returns structured data for review.
    """
    if not file.content_type:
        raise HTTPException(400, "File type not detected")

    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/tiff", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}")

    contents = await file.read()
    if len(contents) > 20 * 1024 * 1024:  # 20MB limit
        raise HTTPException(400, "File too large (max 20MB)")

    try:
        result = await bill_service.process_upload(
            file_bytes=contents,
            filename=file.filename or "bill",
            content_type=file.content_type
        )
        return OCRExtractionResponse(**result)
    except Exception as e:
        raise HTTPException(500, f"Processing failed: {str(e)}")


@router.post("/confirm", response_model=BillResponse)
async def confirm_bill(data: BillConfirm, db: AsyncSession = Depends(get_db)):
    """Confirm extracted data and save bill to database."""
    try:
        bill_data = data.model_dump()
        bill = await bill_service.confirm_and_save(db, bill_data)

        return BillResponse(
            id=bill.id,
            store_id=bill.store_id,
            store_name=bill.store_name,
            store_address=bill.store_address,
            bill_date=bill.bill_date,
            bill_time=bill.bill_time,
            payment_method=bill.payment_method,
            subtotal=float(bill.subtotal or 0),
            tax_amount=float(bill.tax_amount or 0),
            discount=float(bill.discount or 0),
            total_amount=float(bill.total_amount or 0),
            gst_breakdown=bill.gst_breakdown,
            category_id=bill.category_id,
            raw_ocr_text=bill.raw_ocr_text,
            ai_structured=bill.ai_structured,
            ai_warnings=bill.ai_warnings,
            pdf_path=bill.pdf_path,
            upload_timestamp=bill.upload_timestamp,
            geolocation=bill.geolocation,
            items=[],
        )
    except Exception as e:
        raise HTTPException(500, f"Save failed: {str(e)}")


@router.get("", response_model=BillListResponse)
async def list_bills(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: Optional[int] = None,
    store_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    sort_by: str = "upload_timestamp",
    sort_order: str = "desc",
    db: AsyncSession = Depends(get_db)
):
    """Get paginated list of bills with optional filters."""
    bills, total = await bill_service.get_bills(
        db, page, page_size, category_id, store_id, date_from, date_to, sort_by, sort_order
    )

    return BillListResponse(
        bills=[
            BillResponse(
                id=b.id,
                store_id=b.store_id,
                store_name=b.store_name,
                store_address=b.store_address,
                bill_date=b.bill_date,
                bill_time=b.bill_time,
                payment_method=b.payment_method,
                subtotal=float(b.subtotal or 0),
                tax_amount=float(b.tax_amount or 0),
                discount=float(b.discount or 0),
                total_amount=float(b.total_amount or 0),
                gst_breakdown=b.gst_breakdown,
                category_id=b.category_id,
                raw_ocr_text=b.raw_ocr_text,
                ai_structured=b.ai_structured,
                ai_warnings=b.ai_warnings,
                pdf_path=b.pdf_path,
                upload_timestamp=b.upload_timestamp,
                geolocation=b.geolocation,
                items=[
                    {"id": item.id, "item_name": item.item_name, "quantity": float(item.quantity or 0),
                     "unit_price": float(item.unit_price or 0), "total_price": float(item.total_price or 0),
                     "category_tag": item.category_tag, "brand": item.brand}
                    for item in (b.items or [])
                ],
                category_name=b.category.name if b.category else None,
            )
            for b in bills
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{bill_id}", response_model=BillResponse)
async def get_bill(bill_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single bill with all items."""
    bill = await bill_service.get_bill(db, bill_id)
    if not bill:
        raise HTTPException(404, "Bill not found")

    return BillResponse(
        id=bill.id,
        store_id=bill.store_id,
        store_name=bill.store_name,
        store_address=bill.store_address,
        bill_date=bill.bill_date,
        bill_time=bill.bill_time,
        payment_method=bill.payment_method,
        subtotal=float(bill.subtotal or 0),
        tax_amount=float(bill.tax_amount or 0),
        discount=float(bill.discount or 0),
        total_amount=float(bill.total_amount or 0),
        gst_breakdown=bill.gst_breakdown,
        category_id=bill.category_id,
        raw_ocr_text=bill.raw_ocr_text,
        ai_structured=bill.ai_structured,
        ai_warnings=bill.ai_warnings,
        pdf_path=bill.pdf_path,
        upload_timestamp=bill.upload_timestamp,
        geolocation=bill.geolocation,
        items=[
            {"id": item.id, "item_name": item.item_name, "quantity": float(item.quantity or 0),
             "unit_price": float(item.unit_price or 0), "total_price": float(item.total_price or 0),
             "category_tag": item.category_tag, "brand": item.brand}
            for item in (bill.items or [])
        ],
        category_name=bill.category.name if bill.category else None,
    )


@router.delete("/{bill_id}")
async def delete_bill(bill_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a bill and all associated data."""
    deleted = await bill_service.delete_bill(db, bill_id)
    if not deleted:
        raise HTTPException(404, "Bill not found")
    return {"message": "Bill deleted successfully"}


@router.post("/{bill_id}/reprocess", response_model=OCRExtractionResponse)
async def reprocess_bill(bill_id: int, db: AsyncSession = Depends(get_db)):
    """Re-run OCR + LLM on the stored PDF of an existing bill."""
    bill = await bill_service.get_bill(db, bill_id)
    if not bill:
        raise HTTPException(404, "Bill not found")
    if not bill.pdf_path:
        raise HTTPException(400, "No PDF stored for this bill")

    import aiofiles
    async with aiofiles.open(bill.pdf_path, "rb") as f:
        file_bytes = await f.read()

    result = await bill_service.process_upload(
        file_bytes=file_bytes,
        filename=f"reprocess_{bill_id}",
        content_type="application/pdf"
    )
    return OCRExtractionResponse(**result)


@router.get("/{bill_id}/pdf")
async def download_bill_pdf(bill_id: int, db: AsyncSession = Depends(get_db)):
    """Download the original bill PDF."""
    bill = await bill_service.get_bill(db, bill_id)
    if not bill:
        raise HTTPException(404, "Bill not found")
    if not bill.pdf_path:
        raise HTTPException(400, "No PDF stored for this bill")

    import os
    if not os.path.exists(bill.pdf_path):
        raise HTTPException(404, "PDF file not found on disk")

    return FileResponse(
        bill.pdf_path,
        media_type="application/pdf",
        filename=f"bill_{bill_id}.pdf"
    )
