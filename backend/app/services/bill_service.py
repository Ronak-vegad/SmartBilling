"""Bill processing service — orchestrates OCR, LLM, PDF, and database operations."""

import logging
from datetime import date, time, datetime
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload

from app.models.bill import Bill, BillItem
from app.models.store import Store
from app.models.category import Category
from app.services.ocr_service import ocr_service
from app.services.llm_service import llm_service
from app.services.pdf_service import pdf_service
from app.services.vector_service import vector_service

logger = logging.getLogger(__name__)


class BillService:
    """Orchestrates the full bill processing pipeline."""

    async def process_upload(self, file_bytes: bytes, filename: str, content_type: str) -> dict:
        """
        Process an uploaded bill file:
        1. Save as PDF
        2. Run OCR
        3. Run LLM extraction
        4. Return structured data for user review
        """
        # 1. Save the original file as PDF
        pdf_path = await pdf_service.save_pdf(file_bytes, filename)

        # 2. OCR Extraction
        if content_type and "pdf" in content_type.lower():
            ocr_result = await ocr_service.extract_text_from_pdf(file_bytes)
        else:
            ocr_result = await ocr_service.extract_text_from_image(file_bytes)

        raw_text = ocr_result["raw_text"]
        confidence = ocr_result["confidence"]

        # 3. LLM Structured Extraction
        extracted_data = await llm_service.extract_bill_data(raw_text)

        return {
            "raw_ocr_text": raw_text,
            "extracted_data": extracted_data,
            "warnings": extracted_data.get("warnings", []),
            "confidence": confidence,
            "pdf_path": pdf_path,
            "extraction_method": ocr_result.get("method", "ocr")
        }

    async def confirm_and_save(self, db: AsyncSession, bill_data: dict) -> Bill:
        """
        Save confirmed bill data to the database.
        Also indexes the bill in FAISS for semantic search.
        """
        # Find or create store
        store_id = None
        if bill_data.get("store_name"):
            store_id = await self._find_or_create_store(
                db, bill_data["store_name"], bill_data.get("store_address"),
                bill_data.get("category_id")
            )

        # Parse date and time
        bill_date = None
        if bill_data.get("bill_date"):
            try:
                if isinstance(bill_data["bill_date"], str):
                    bill_date = date.fromisoformat(bill_data["bill_date"])
                else:
                    bill_date = bill_data["bill_date"]
            except (ValueError, TypeError):
                bill_date = date.today()
        else:
            bill_date = date.today()

        bill_time = None
        if bill_data.get("bill_time"):
            try:
                if isinstance(bill_data["bill_time"], str):
                    bill_time = time.fromisoformat(bill_data["bill_time"])
                else:
                    bill_time = bill_data["bill_time"]
            except (ValueError, TypeError):
                pass

        # Create bill record
        bill = Bill(
            store_id=store_id,
            category_id=bill_data.get("category_id"),
            store_name=bill_data.get("store_name"),
            store_address=bill_data.get("store_address"),
            bill_date=bill_date,
            bill_time=bill_time,
            payment_method=bill_data.get("payment_method"),
            subtotal=float(bill_data.get("subtotal", 0) or 0),
            tax_amount=float(bill_data.get("tax_amount", 0) or 0),
            discount=float(bill_data.get("discount", 0) or 0),
            total_amount=float(bill_data.get("total_amount", 0) or 0),
            gst_breakdown=bill_data.get("gst_breakdown"),
            raw_ocr_text=bill_data.get("raw_ocr_text"),
            ai_structured=bill_data.get("ai_structured"),
            ai_warnings=bill_data.get("ai_warnings"),
            pdf_path=bill_data.get("pdf_path"),
            geolocation=bill_data.get("geolocation"),
        )

        db.add(bill)
        await db.flush()

        # Add items
        for item_data in bill_data.get("items", []):
            item = BillItem(
                bill_id=bill.id,
                item_name=item_data.get("item_name", "Unknown Item"),
                quantity=float(item_data.get("quantity", 1) or 1),
                unit_price=float(item_data.get("unit_price", 0) or 0),
                total_price=float(item_data.get("total_price", 0) or 0),
                category_tag=item_data.get("category_tag"),
                brand=item_data.get("brand"),
            )
            db.add(item)

        await db.flush()

        # Index in FAISS for semantic search
        bill_text = self._create_bill_text(bill_data)
        await vector_service.add_bill(
            bill_id=bill.id,
            bill_text=bill_text,
            metadata={
                "store_name": bill_data.get("store_name"),
                "bill_date": str(bill_date),
                "total_amount": float(bill_data.get("total_amount", 0) or 0),
                "category_id": bill_data.get("category_id"),
                "items_summary": ", ".join(
                    item.get("item_name", "") for item in bill_data.get("items", [])[:10]
                )
            }
        )

        return bill

    async def get_bills(
        self, db: AsyncSession, page: int = 1, page_size: int = 20,
        category_id: Optional[int] = None, store_id: Optional[int] = None,
        date_from: Optional[date] = None, date_to: Optional[date] = None,
        sort_by: str = "upload_timestamp", sort_order: str = "desc"
    ) -> tuple:
        """Get paginated, filtered list of bills."""
        query = select(Bill).options(selectinload(Bill.items))

        if category_id:
            query = query.where(Bill.category_id == category_id)
        if store_id:
            query = query.where(Bill.store_id == store_id)
        if date_from:
            query = query.where(Bill.bill_date >= date_from)
        if date_to:
            query = query.where(Bill.bill_date <= date_to)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Sort
        sort_col = getattr(Bill, sort_by, Bill.upload_timestamp)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        # Paginate
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await db.execute(query)
        bills = result.scalars().unique().all()

        return bills, total

    async def get_bill(self, db: AsyncSession, bill_id: int) -> Optional[Bill]:
        """Get a single bill with items."""
        query = select(Bill).options(selectinload(Bill.items)).where(Bill.id == bill_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def delete_bill(self, db: AsyncSession, bill_id: int) -> bool:
        """Delete a bill and its associated data."""
        bill = await self.get_bill(db, bill_id)
        if not bill:
            return False

        # Delete PDF
        if bill.pdf_path:
            await pdf_service.delete_pdf(bill.pdf_path)

        # Remove from FAISS
        await vector_service.remove_bill(bill_id)

        # Delete from DB
        await db.delete(bill)
        return True

    async def _find_or_create_store(
        self, db: AsyncSession, name: str,
        address: Optional[str] = None, category_id: Optional[int] = None
    ) -> int:
        """Find existing store by name or create a new one."""
        query = select(Store).where(func.lower(Store.name) == name.lower())
        result = await db.execute(query)
        store = result.scalar_one_or_none()

        if store:
            return store.id

        new_store = Store(
            name=name,
            address=address,
            category_id=category_id,
        )
        db.add(new_store)
        await db.flush()
        return new_store.id

    def _create_bill_text(self, bill_data: dict) -> str:
        """Create a text representation of a bill for vector indexing."""
        parts = []
        if bill_data.get("store_name"):
            parts.append(f"Store: {bill_data['store_name']}")
        if bill_data.get("bill_date"):
            parts.append(f"Date: {bill_data['bill_date']}")
        if bill_data.get("total_amount"):
            parts.append(f"Total: ₹{bill_data['total_amount']}")
        if bill_data.get("payment_method"):
            parts.append(f"Payment: {bill_data['payment_method']}")

        items = bill_data.get("items", [])
        if items:
            item_names = [item.get("item_name", "") for item in items]
            parts.append(f"Items: {', '.join(item_names)}")

        return " | ".join(parts)


bill_service = BillService()
