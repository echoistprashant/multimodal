"""Text-Based LLM Extraction Engine.

Executes structured extraction using OpenAI/Local LLM APIs or zero-cost deterministic
local mock extraction fallback when operating in offline/free-tier mode.
"""

import json
import os
import re
import time
from typing import Any, Dict, Optional

import httpx

from app.core.logging import get_logger
from app.extraction.prompt_schema import FormattedExtractionPrompt
from app.extraction.repair import repair_and_parse_json
from app.extraction.schema import ExtractorProtocol, LLMExtractionResult
from app.schemas.validation_rules import sanitize_extraction_payload

logger = get_logger("app.extraction.text_llm")


class TextLLMExtractor(ExtractorProtocol):
    """Text-based structured LLM extractor supporting live API and zero-cost mock fallbacks."""

    def __init__(
        self,
        model_name: str = "mock-gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self.model_name = model_name
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or ""
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self._transport = transport

    async def extract(self, prompt: FormattedExtractionPrompt) -> LLMExtractionResult:
        """Execute extraction on the provided prompt context."""
        start_time = time.perf_counter()

        # Offline / Mock Fallback Mode (zero external cloud dependencies)
        if not self.api_key or self.api_key == "mock-key" or "mock" in self.model_name.lower():
            logger.info(f"Extracting with zero-cost deterministic mock extractor ({self.model_name})")
            return self._heuristic_mock_extract(prompt, start_time)

        return await self._call_openai_compatible_llm(prompt, start_time)

    async def _call_openai_compatible_llm(
        self,
        prompt: FormattedExtractionPrompt,
        start_time: float,
    ) -> LLMExtractionResult:
        """Invoke OpenAI-compatible text chat completions endpoint."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": prompt.system_prompt},
                {"role": "user", "content": prompt.user_prompt},
            ],
            "temperature": 0.1,
        }
        try:
            async with httpx.AsyncClient(timeout=60.0, transport=self._transport) as client:
                response = await client.post(url, headers=headers, json=body)
                response.raise_for_status()
                resp_json = response.json()

            raw_content = resp_json["choices"][0]["message"].get("content") or ""
            usage = resp_json.get("usage", {})
            parsed = repair_and_parse_json(raw_content)
            sanitized = sanitize_extraction_payload(parsed)
            latency = round((time.perf_counter() - start_time) * 1000, 2)
            return LLMExtractionResult(
                raw_response=raw_content,
                parsed_json=sanitized,
                model_name=self.model_name,
                prompt_tokens=int(usage.get("prompt_tokens", 0)),
                completion_tokens=int(usage.get("completion_tokens", 0)),
                latency_ms=latency,
                success=True,
            )
        except Exception as err:
            latency = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error(f"Live TextLLM invocation failed ({self.model_name}): {err}")
            return LLMExtractionResult(
                raw_response="",
                parsed_json={},
                model_name=self.model_name,
                latency_ms=latency,
                success=False,
                error_message=str(err),
            )

    def _heuristic_mock_extract(
        self,
        prompt: FormattedExtractionPrompt,
        start_time: float,
    ) -> LLMExtractionResult:
        """Deterministic heuristic extractor parsing values directly from prompt text for test fidelity."""
        text = prompt.user_prompt
        doc_type = prompt.target_schema_name.lower()
        extracted: Dict[str, Any] = {}

        # 1. Invoice extraction heuristics
        if "invoice" in doc_type:
            inv_match = re.search(r"\b(?:invoice|inv)\s*(?:no|number|#)?\s*[:#]\s*([A-Za-z0-9-]+)", text, re.I)
            if not inv_match:
                inv_match = re.search(r"#\s*([A-Za-z0-9-]+)", text)
            inv_num = inv_match.group(1) if inv_match else "INV-1001"

            vendor_match = re.search(r"vendor[:\s]+([^\n\r]+)", text, re.I)
            vendor_name = vendor_match.group(1).strip() if vendor_match else "Acme Logistics Corp"

            amounts = re.findall(r"\$\s*(\d+(?:,\d{3})*(?:\.\d{2})?)", text)
            numeric_amounts = [float(a.replace(",", "")) for a in amounts] if amounts else [1000.0]

            total_val = max(numeric_amounts) if numeric_amounts else 1000.0
            subtotal_val = min(numeric_amounts) if len(numeric_amounts) > 1 else total_val

            extracted = {
                "doc_type": "invoice",
                "invoice_number": inv_num,
                "vendor": {"name": vendor_name},
                "total_amount": total_val,
                "subtotal": subtotal_val,
                "tax_amount": round(total_val - subtotal_val, 2) if total_val > subtotal_val else 0.0,
                "currency": "USD",
                "line_items": [
                    {"description": "Professional Services", "amount": subtotal_val, "quantity": 1.0}
                ],
            }

        # 2. Receipt extraction heuristics
        elif "receipt" in doc_type:
            merchant_match = re.search(r"^(?:[^\n\r]+)", text.strip().split("<document_content>")[-1].strip())
            merchant = merchant_match.group(0) if merchant_match else "Retail Store"

            amounts = re.findall(r"\$\s*(\d+(?:\.\d{2})?)", text)
            total_val = float(amounts[-1]) if amounts else 45.00

            extracted = {
                "doc_type": "receipt",
                "merchant_name": merchant.strip(),
                "total_amount": total_val,
                "currency": "USD",
            }

        else:
            extracted = {
                "doc_type": doc_type,
                "total_amount": 100.00,
            }

        sanitized = sanitize_extraction_payload(extracted)
        latency = round((time.perf_counter() - start_time) * 1000, 2)

        return LLMExtractionResult(
            raw_response=json.dumps(sanitized),
            parsed_json=sanitized,
            model_name=self.model_name,
            prompt_tokens=len(prompt.system_prompt) // 4,
            completion_tokens=len(json.dumps(sanitized)) // 4,
            latency_ms=latency,
            success=True,
        )
