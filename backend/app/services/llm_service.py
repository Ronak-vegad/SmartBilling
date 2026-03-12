"""LLM service using Ollama for structured bill data extraction."""

import httpx
import json
import re
import logging
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """You are an expert Indian bill/invoice data extraction AI. Given the raw text from a bill or invoice, extract structured data in strict JSON format.

CRITICAL RULES FOR INDIAN INVOICES:

UNDERSTANDING INVOICE TABLE COLUMNS:
- Indian invoices have a table with columns like: Description, Unit Price, Discount, Qty, Net Amount, Tax Rate, Tax Type, Tax Amount, Total Amount
- "Net Amount" = price BEFORE tax (this is what goes into item's "total_price" if there is no separate Total Amount column per item)
- "Total Amount" per item = price AFTER tax for that item
- The "TOTAL:" row at the bottom of the table is the FINAL bill total

WHAT GOES WHERE:
- subtotal = Sum of all "Net Amount" values = total BEFORE tax. If not available, calculate: total_amount - tax_amount
- tax_amount = Sum of all "Tax Amount" values (CGST + SGST combined, or IGST total)
- total_amount = The FINAL "TOTAL" amount at the bottom of the invoice. This is the amount the customer pays.
- If "Amount in Words" is present (e.g., "One Thousand Five Hundred Eighty-nine only"), this IS the total_amount. Use it to verify your total_amount number.

ITEMS:
- Extract ONLY items from the invoice table rows. Each row in the table = one item.
- For each item: unit_price = "Unit Price" column, total_price = "Net Amount" or "Total Amount" column (whichever represents the final per-item amount BEFORE tax)
- If shipping has ₹0.00 as Total Amount, you may include it but with total_price = 0
- Do NOT extract marketplace fees, delivery charges, or other text outside the invoice table as items

CURRENCY PARSING:
- Indian Rupees use format like ₹1,346.61 or Rs.1,589.00
- ALWAYS remove the ₹/Rs symbol AND commas. Example: "₹1,346.61" → 1346.61, "₹1,589.00" → 1589.00
- Return ONLY plain numbers, no symbols, no commas

DATES:
- Convert Indian date formats to YYYY-MM-DD. Examples: "18.06.2025" → "2025-06-18", "18/06/2025" → "2025-06-18"

GST:
- Extract CGST, SGST, or IGST amounts into gst_breakdown
- tax_amount = total of all taxes

STORE NAME:
- For marketplace invoices (Amazon, Flipkart), use the SELLER name (e.g., "Greens Industries"), NOT "Amazon" or "ASSPL-Amazon..."
- Look for "Sold by", "Seller", or the company name signing the invoice (e.g., "For Greens Industries")

PAYMENT METHOD:
- Look for "Payment Mode", "Paid by", "COD", "Cash on Delivery", "Prepaid", "Online", "UPI", "Card"

OTHER:
- If a field cannot be determined, use null
- Flag any mathematical inconsistencies in "warnings"
- For category_tag: grocery, dairy, snack, beverage, household, electronics, personal_care, meat, produce, bakery, frozen, clothing, other
- Detect brand name from item description for "brand" field

IMPORTANT: Output ONLY valid JSON. No markdown, no explanation. ALL numeric values must be plain numbers.

JSON Schema:
{{
  "store_name": "string or null",
  "store_address": "string or null",
  "date": "YYYY-MM-DD or null",
  "time": "HH:MM or null",
  "payment_method": "string or null",
  "subtotal": 0.0,
  "tax_amount": 0.0,
  "gst_breakdown": {{"cgst": 0.0, "sgst": 0.0, "igst": 0.0}},
  "discount": 0.0,
  "total_amount": 0.0,
  "items": [
    {{
      "item_name": "string",
      "quantity": 1.0,
      "unit_price": 0.0,
      "total_price": 0.0,
      "category_tag": "string or null",
      "brand": "string or null"
    }}
  ],
  "warnings": ["list of any issues found"]
}}

Raw Text:
{ocr_text}"""


class LLMService:
    """Handles interaction with Ollama for structured data extraction."""

    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.embed_model = settings.ollama_embed_model

    async def extract_bill_data(self, ocr_text: str) -> dict:
        """
        Send OCR text to Ollama and get structured JSON back.
        Includes validation and error handling.
        """
        prompt = EXTRACTION_PROMPT.format(ocr_text=ocr_text)

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 4096,
                        }
                    }
                )
                response.raise_for_status()
                result = response.json()
                raw_response = result.get("response", "")

            # Parse JSON from response
            extracted = self._parse_json_response(raw_response)

            # Validate extracted data
            validated = self._validate_extracted_data(extracted)

            return validated

        except httpx.HTTPError as e:
            logger.error(f"Ollama API error: {e}")
            raise RuntimeError(f"LLM extraction failed: {str(e)}")
        except Exception as e:
            logger.error(f"LLM extraction error: {e}")
            raise RuntimeError(f"LLM extraction failed: {str(e)}")

    def _parse_json_response(self, raw_response: str) -> dict:
        """Extract JSON from LLM response, handling potential extra text."""
        # Try direct parse first
        try:
            return json.loads(raw_response.strip())
        except json.JSONDecodeError:
            pass

        # Try extracting JSON from markdown code block
        json_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", raw_response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Try finding JSON object in the text
        json_match = re.search(r"\{.*\}", raw_response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

        logger.warning(f"Could not parse JSON from LLM response: {raw_response[:200]}")
        return self._empty_extraction()

    def _validate_extracted_data(self, data: dict) -> dict:
        """Validate and fix extracted data."""
        warnings = data.get("warnings", [])

        # Ensure all required fields exist
        defaults = {
            "store_name": None,
            "store_address": None,
            "date": None,
            "time": None,
            "payment_method": None,
            "subtotal": 0.0,
            "tax_amount": 0.0,
            "gst_breakdown": None,
            "discount": 0.0,
            "total_amount": 0.0,
            "items": [],
            "warnings": warnings
        }

        for key, default in defaults.items():
            if key not in data:
                data[key] = default

        # Fix payment_method if it's the string "null"
        if data.get("payment_method") in ("null", "None", "none"):
            data["payment_method"] = None

        # Validate numeric fields (strip currency symbols & commas)
        for field in ["subtotal", "tax_amount", "discount", "total_amount"]:
            data[field] = self._parse_currency(data.get(field))

        # Validate items
        valid_items = []
        for item in data.get("items", []):
            if isinstance(item, dict) and item.get("item_name"):
                for num_field in ["quantity", "unit_price", "total_price"]:
                    item[num_field] = self._parse_currency(item.get(num_field, 0))
                if item["quantity"] == 0:
                    item["quantity"] = 1.0
                valid_items.append(item)
        data["items"] = valid_items

        # --- Auto-fix: If subtotal == total_amount and tax > 0, LLM likely confused them ---
        # In Indian invoices: subtotal (before tax) + tax = total_amount
        # If LLM put the total in the subtotal field, fix it
        if (data["subtotal"] > 0 and data["tax_amount"] > 0 and
                abs(data["subtotal"] - data["total_amount"]) < 1.0):
            corrected_subtotal = data["total_amount"] - data["tax_amount"] + data["discount"]
            if corrected_subtotal > 0:
                data["subtotal"] = round(corrected_subtotal, 2)

        # --- Auto-fix: If subtotal is 0 but we have total and tax, calculate it ---
        if data["subtotal"] == 0 and data["total_amount"] > 0 and data["tax_amount"] > 0:
            data["subtotal"] = round(data["total_amount"] - data["tax_amount"] + data["discount"], 2)

        # Mathematical validation (with ₹5 tolerance for rounding)
        tolerance = 5.0

        if data["items"]:
            calculated_item_total = sum(item.get("total_price", 0) for item in data["items"])
            # Compare item total to subtotal
            if data["subtotal"] > 0 and abs(calculated_item_total - data["subtotal"]) > tolerance:
                warnings.append(
                    f"Item total ({calculated_item_total:.2f}) doesn't match subtotal ({data['subtotal']:.2f})"
                )

        expected_total = data["subtotal"] + data["tax_amount"] - data["discount"]
        if data["total_amount"] > 0 and data["subtotal"] > 0:
            if abs(expected_total - data["total_amount"]) > tolerance:
                warnings.append(
                    f"Calculated total ({expected_total:.2f}) doesn't match extracted total ({data['total_amount']:.2f})"
                )

        data["warnings"] = warnings
        return data

    @staticmethod
    def _parse_currency(value) -> float:
        """Parse a currency value, stripping symbols like ₹, Rs, commas."""
        if value is None:
            return 0.0
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            # Remove currency symbols and commas
            cleaned = value.replace("₹", "").replace("Rs", "").replace("Rs.", "")
            cleaned = cleaned.replace(",", "").strip()
            try:
                return float(cleaned)
            except (ValueError, TypeError):
                return 0.0
        return 0.0

    def _empty_extraction(self) -> dict:
        """Return empty extraction template."""
        return {
            "store_name": None,
            "store_address": None,
            "date": None,
            "time": None,
            "payment_method": None,
            "subtotal": 0.0,
            "tax_amount": 0.0,
            "gst_breakdown": None,
            "discount": 0.0,
            "total_amount": 0.0,
            "items": [],
            "warnings": ["Failed to extract data from OCR text"]
        }

    async def generate_embedding(self, text: str) -> list:
        """Generate text embedding using Ollama embeddings API."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={
                        "model": self.embed_model,
                        "prompt": text
                    }
                )
                response.raise_for_status()
                result = response.json()
                return result.get("embedding", [])
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return []

    async def check_health(self) -> bool:
        """Check if Ollama is running and model is available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False


llm_service = LLMService()
