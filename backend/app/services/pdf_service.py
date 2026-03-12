"""PDF storage service for bill document management."""

import os
import uuid
import aiofiles
from PIL import Image
import io
from datetime import datetime
import logging
from app.config import settings

logger = logging.getLogger(__name__)


class PDFService:
    """Handles PDF storage, conversion, and retrieval."""

    def __init__(self):
        self.storage_path = settings.pdf_storage_path
        os.makedirs(self.storage_path, exist_ok=True)

    def _generate_filename(self, original_name: str = "bill") -> str:
        """Generate a unique filename for storage."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        return f"{timestamp}_{unique_id}_{original_name}.pdf"

    async def save_pdf(self, file_bytes: bytes, original_filename: str = "bill") -> str:
        """
        Save a PDF file to storage. If input is an image, convert to PDF first.
        Returns the relative path to the stored file.
        """
        try:
            filename = self._generate_filename(original_filename)
            filepath = os.path.join(self.storage_path, filename)

            # Check if the file is an image (not PDF)
            if self._is_image(file_bytes):
                pdf_bytes = self._image_to_pdf(file_bytes)
            else:
                pdf_bytes = file_bytes

            async with aiofiles.open(filepath, "wb") as f:
                await f.write(pdf_bytes)

            logger.info(f"Saved PDF: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Failed to save PDF: {e}")
            raise RuntimeError(f"PDF storage failed: {str(e)}")

    def _is_image(self, file_bytes: bytes) -> bool:
        """Check if file bytes represent an image."""
        try:
            Image.open(io.BytesIO(file_bytes))
            return True
        except Exception:
            return False

    def _image_to_pdf(self, image_bytes: bytes) -> bytes:
        """Convert an image to PDF bytes."""
        try:
            img = Image.open(io.BytesIO(image_bytes))
            if img.mode == "RGBA":
                img = img.convert("RGB")

            pdf_buffer = io.BytesIO()
            img.save(pdf_buffer, format="PDF", resolution=300)
            return pdf_buffer.getvalue()

        except Exception as e:
            logger.error(f"Image to PDF conversion failed: {e}")
            raise RuntimeError(f"Image to PDF conversion failed: {str(e)}")

    async def get_pdf_path(self, stored_path: str) -> str:
        """Get the full filesystem path for a stored PDF."""
        if os.path.isabs(stored_path):
            return stored_path
        return os.path.join(self.storage_path, stored_path)

    async def delete_pdf(self, stored_path: str) -> bool:
        """Delete a stored PDF file."""
        try:
            full_path = await self.get_pdf_path(stored_path)
            if os.path.exists(full_path):
                os.remove(full_path)
                logger.info(f"Deleted PDF: {full_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete PDF: {e}")
            return False


pdf_service = PDFService()
