"""OCR service using Tesseract for text extraction from bills."""

import pytesseract
from PIL import Image
import fitz  # PyMuPDF - no external poppler dependency needed
import io
import logging
from app.config import settings
from app.utils.image_preprocessing import preprocess_for_ocr

logger = logging.getLogger(__name__)

# Configure Tesseract path
pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd


class OCRService:
    """Handles OCR extraction from images and PDFs."""

    @staticmethod
    async def extract_text_from_image(image_bytes: bytes) -> dict:
        """
        Extract text from an image using Tesseract OCR.
        Returns raw text and confidence score.
        """
        try:
            # Preprocess image for better OCR
            preprocessed = preprocess_for_ocr(image_bytes)

            # Run Tesseract with detailed output
            ocr_data = pytesseract.image_to_data(
                preprocessed,
                output_type=pytesseract.Output.DICT,
                config="--oem 3 --psm 6"
            )

            # Calculate average confidence (exclude -1 confidence values)
            confidences = [int(c) for c in ocr_data["conf"] if int(c) > 0]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

            # Get full text
            raw_text = pytesseract.image_to_string(
                preprocessed,
                config="--oem 3 --psm 6"
            )

            return {
                "raw_text": raw_text.strip(),
                "confidence": round(avg_confidence, 2),
                "word_count": len([w for w in ocr_data["text"] if w.strip()])
            }

        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            raise RuntimeError(f"OCR extraction failed: {str(e)}")

    @staticmethod
    async def extract_text_from_pdf(pdf_bytes: bytes) -> dict:
        """
        Extract text from a PDF.
        Strategy:
          1. Try direct text extraction (PyMuPDF) — perfect for digital PDFs
          2. Fall back to OCR only if PDF has no embedded text (scanned docs)
        """
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            page_count = len(doc)

            # --- Attempt 1: Direct text extraction (accurate for digital PDFs) ---
            all_text = []
            for i, page in enumerate(doc):
                text = page.get_text("text")
                if text and text.strip():
                    all_text.append(f"--- Page {i + 1} ---\n{text.strip()}")

            combined_direct = "\n\n".join(all_text).strip()

            # If we got meaningful text (more than just a few chars), use it
            if len(combined_direct) > 50:
                doc.close()
                logger.info(f"PDF direct extraction: {page_count} pages, {len(combined_direct)} chars")
                return {
                    "raw_text": combined_direct,
                    "confidence": 99.0,
                    "page_count": page_count,
                    "method": "direct"
                }

            # --- Attempt 2: Fallback to OCR for scanned/image-only PDFs ---
            logger.info("PDF has no embedded text, falling back to OCR...")
            all_text = []
            total_confidence = 0.0

            for i, page in enumerate(doc):
                zoom = 300 / 72
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                img_bytes = pix.tobytes("png")

                result = await OCRService.extract_text_from_image(img_bytes)
                all_text.append(f"--- Page {i + 1} ---\n{result['raw_text']}")
                total_confidence += result["confidence"]

            doc.close()
            avg_confidence = total_confidence / page_count if page_count else 0.0

            return {
                "raw_text": "\n\n".join(all_text),
                "confidence": round(avg_confidence, 2),
                "page_count": page_count,
                "method": "ocr"
            }

        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            raise RuntimeError(f"PDF extraction failed: {str(e)}")


ocr_service = OCRService()
