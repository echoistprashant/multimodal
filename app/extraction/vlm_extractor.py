"""Multimodal Vision-Language Model (VLM) Extraction Engine.

Executes direct visual document extraction using NVIDIA NIM
(nvidia/nemotron-3.5-super-vl-120b-a12b), OpenAI-compatible Vision endpoints,
or local deterministic multimodal mock fallbacks for offline/free-tier execution.
"""

import base64
import json
import os
import time
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.extraction.repair import repair_and_parse_json
from app.extraction.schema import LLMExtractionResult
from app.extraction.vlm_schema import MultimodalPayload, VLMExtractorProtocol
from app.schemas.validation_rules import sanitize_extraction_payload

logger = get_logger("app.extraction.vlm_extractor")


class MultimodalVLMExtractor(VLMExtractorProtocol):
    """Vision-language model extractor supporting NVIDIA NIM Nemotron-VL and mock fallbacks."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        enable_thinking: bool = True,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.VLM_MODEL
        self.base_url = (base_url or settings.VLM_BASE_URL).rstrip("/")
        self.api_key = (
            api_key
            or settings.NVIDIA_API_KEY
            or os.environ.get("NVIDIA_API_KEY", "")
            or (settings.LLM_API_KEY if settings.LLM_API_KEY != "mock-key" else "")
        )
        self.enable_thinking = enable_thinking
        self._transport = transport

    def _build_nvidia_request_body(self, payload: MultimodalPayload) -> Dict[str, Any]:
        """Build OpenAI-compatible multimodal chat completions payload for Nemotron-VL."""
        user_content: List[Dict[str, Any]] = [
            {"type": "text", "text": payload.prompt.user_prompt},
        ]

        for idx, img_bytes in enumerate(payload.image_bytes_list):
            mime = (
                payload.image_mime_types[idx]
                if idx < len(payload.image_mime_types)
                else "image/png"
            )
            b64_img = base64.b64encode(img_bytes).decode("ascii")
            user_content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64_img}"},
                }
            )

        return {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": payload.prompt.system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.2,
            "top_p": 0.95,
            "max_tokens": 16384,
            "seed": 42,
            "chat_template_kwargs": {"enable_thinking": self.enable_thinking},
            "stream": False,
        }

    async def extract_multimodal(self, payload: MultimodalPayload) -> LLMExtractionResult:
        """Execute multimodal vision extraction over provided prompt and image frames."""
        start_time = time.perf_counter()
        logger.info(
            f"Invoking Multimodal VLM ({self.model_name}) with {len(payload.image_bytes_list)} image frames."
        )

        # Deterministic Mock Execution for test isolation and offline operation
        if not self.api_key or self.api_key == "mock-key" or "mock" in self.model_name.lower():
            return self._heuristic_mock_vision_extract(payload, start_time)

        return await self._call_openai_compatible_vlm(payload, start_time)

    async def _call_openai_compatible_vlm(
        self,
        payload: MultimodalPayload,
        start_time: float,
    ) -> LLMExtractionResult:
        """Invoke NVIDIA NIM / OpenAI-compatible Vision chat completions endpoint."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        request_body = self._build_nvidia_request_body(payload)

        try:
            async with httpx.AsyncClient(timeout=120.0, transport=self._transport) as client:
                response = await client.post(url, headers=headers, json=request_body)
                response.raise_for_status()
                resp_json = response.json()

            choice = resp_json["choices"][0]
            raw_content = choice["message"].get("content") or ""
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
            logger.error(f"Live VLM invocation failed ({self.model_name}): {err}")
            return LLMExtractionResult(
                raw_response="",
                parsed_json={},
                model_name=self.model_name,
                latency_ms=latency,
                success=False,
                error_message=str(err),
            )

    def _heuristic_mock_vision_extract(
        self,
        payload: MultimodalPayload,
        start_time: float,
    ) -> LLMExtractionResult:
        """Simulate high-fidelity multimodal visual extraction."""
        doc_type = payload.prompt.target_schema_name.lower()
        extracted: Dict[str, Any] = {}

        if "invoice" in doc_type:
            extracted = {
                "doc_type": "invoice",
                "invoice_number": "INV-VLM-2026",
                "vendor": {"name": "Apex Visual Systems Inc"},
                "customer": {"name": "Enterprise Client LLC"},
                "total_amount": 3450.00,
                "subtotal": 3000.00,
                "tax_amount": 450.00,
                "currency": "USD",
                "line_items": [
                    {
                        "description": "Multimodal GPU Compute Cluster",
                        "quantity": 1.0,
                        "unit_price": 3000.00,
                        "amount": 3000.00,
                    }
                ],
            }
        elif "receipt" in doc_type:
            extracted = {
                "doc_type": "receipt",
                "merchant_name": "Coffee Roasters Express",
                "total_amount": 14.50,
                "currency": "USD",
            }
        else:
            extracted = {
                "doc_type": doc_type,
                "total_amount": 500.00,
            }

        sanitized = sanitize_extraction_payload(extracted)
        latency = round((time.perf_counter() - start_time) * 1000, 2)

        return LLMExtractionResult(
            raw_response=json.dumps(sanitized),
            parsed_json=sanitized,
            model_name=self.model_name,
            prompt_tokens=len(payload.image_bytes_list) * 256 + 100,
            completion_tokens=len(json.dumps(sanitized)) // 4,
            latency_ms=latency,
            success=True,
        )
