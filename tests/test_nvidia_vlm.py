"""Unit tests for NVIDIA NIM Nemotron-3.5-Super-VL Multimodal Extractor."""

import asyncio
import json
import httpx

from app.extraction.prompt_builder import ExtractionPromptBuilder
from app.extraction.vlm_extractor import MultimodalVLMExtractor
from app.extraction.vlm_schema import MultimodalPayload
from app.schemas.invoice import InvoiceSchema


def test_nvidia_nim_nemotron_vl_payload_and_response() -> None:
    """Verify NVIDIA NIM endpoint payload format, thinking kwargs, and JSON parsing."""
    captured_request: dict = {}

    def mock_handler(request: httpx.Request) -> httpx.Response:
        captured_request["url"] = str(request.url)
        captured_request["auth"] = request.headers.get("Authorization")
        captured_request["body"] = json.loads(request.content.decode("utf-8"))

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '```json\n{"invoice_number": "NV-2026-01", "vendor": {"name": "NVIDIA Corp"}, "total_amount": "$4,500.00"}\n```'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 312, "completion_tokens": 45},
            },
        )

    async def _run() -> None:
        prompt = ExtractionPromptBuilder.from_model(InvoiceSchema, "Sample Invoice")
        extractor = MultimodalVLMExtractor(
            model_name="nvidia/nemotron-3.5-super-vl-120b-a12b",
            api_key="nvapi-test-key",
            base_url="https://integrate.api.nvidia.com/v1",
            transport=httpx.MockTransport(mock_handler),
        )
        payload = MultimodalPayload(
            prompt=prompt,
            image_bytes_list=[b"\x89PNG\r\n\x1a\nfake-image"],
            image_mime_types=["image/png"],
        )
        res = await extractor.extract_multimodal(payload)

        assert res.success is True
        assert res.model_name == "nvidia/nemotron-3.5-super-vl-120b-a12b"
        assert res.parsed_json["invoice_number"] == "NV-2026-01"
        assert res.parsed_json["total_amount"] == 4500.0
        assert res.prompt_tokens == 312

        assert captured_request["url"] == "https://integrate.api.nvidia.com/v1/chat/completions"
        assert captured_request["auth"] == "Bearer nvapi-test-key"
        body = captured_request["body"]
        assert body["model"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"
        assert body["chat_template_kwargs"] == {"enable_thinking": True}
        assert body["messages"][1]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")

    asyncio.run(_run())
