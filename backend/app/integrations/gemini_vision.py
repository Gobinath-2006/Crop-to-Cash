from dataclasses import dataclass
import base64
import json
import logging
from typing import Any

import httpx

from app.core.config import get_settings


logger = logging.getLogger(__name__)


DISCLAIMER_EN = (
    "Prices and recommendations are estimates, not guarantees. "
    "Actual values depend on quality, location, demand and market conditions."
)
DISCLAIMER_TA = "விலைகள் மற்றும் பரிந்துரைகள் மதிப்பீடுகள் மட்டுமே; உத்தரவாதம் அல்ல."

SUPPORTED_CATEGORY_KEYS = [
    "coconut_husk",
    "coconut_shell",
    "rice_husk",
    "sugarcane_bagasse",
    "banana_stem",
    "groundnut_shell",
    "maize_cob",
    "paddy_straw",
]


@dataclass
class VisionScanOutput:
    material_key: str
    confidence: float
    quality_suggestion: str
    is_demo_fallback: bool
    fallback_reason: str | None = None
    raw_response: dict[str, Any] | None = None


class GeminiVisionService:
    """Backend-only Gemini Vision API integration with explicit development fallback."""

    def __init__(self):
        self.settings = get_settings()

    async def identify_material(
        self, image_bytes: bytes, mime_type: str = "image/jpeg", filename_hint: str = ""
    ) -> VisionScanOutput:
        if not self.settings.GEMINI_API_KEY:
            return self._fallback_classification(
                filename_hint=filename_hint,
                reason="GEMINI_API_KEY is not configured; using clearly labelled demo fallback.",
            )

        b64_data = base64.b64encode(image_bytes).decode("ascii")
        prompt = (
            "You are an agricultural waste classifier for Tamil Nadu, India. "
            "Classify the uploaded image into exactly ONE of these keys: "
            f"{', '.join(SUPPORTED_CATEGORY_KEYS)}. "
            "Respond strictly in JSON with keys: "
            '{"material_key": str, "confidence": float (0-100), "quality_suggestion": str}. '
            "If the image is unclear or not one of the 8 agricultural waste materials, "
            "still choose the closest category and set confidence below 50."
        )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.GEMINI_MODEL}:generateContent"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": mime_type, "data": b64_data}},
                    ]
                }
            ],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    params={"key": self.settings.GEMINI_API_KEY},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()

            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "{}")
            )
            parsed = json.loads(text)
            m_key = parsed.get("material_key", "coconut_husk")
            if m_key not in SUPPORTED_CATEGORY_KEYS:
                m_key = "coconut_husk"
            conf = float(parsed.get("confidence", 75.0))
            conf = max(0.0, min(100.0, conf))
            return VisionScanOutput(
                material_key=m_key,
                confidence=round(conf, 2),
                quality_suggestion=str(
                    parsed.get("quality_suggestion", "Ensure material is dry and free of debris.")
                ),
                is_demo_fallback=False,
                raw_response=parsed,
            )
        except Exception as exc:
            logger.warning("Gemini Vision API failed (%s); falling back cleanly.", exc)
            return self._fallback_classification(
                filename_hint=filename_hint,
                reason=f"Gemini API call failed ({type(exc).__name__}); demo fallback returned.",
            )

    def _fallback_classification(self, filename_hint: str, reason: str) -> VisionScanOutput:
        hint = filename_hint.lower()
        mapping = [
            (("shell", "sirattai"), "coconut_shell"),
            (("husk", "coir", "mattai"), "coconut_husk"),
            (("rice", "umi", "paddy_husk"), "rice_husk"),
            (("bagasse", "sugarcane", "karumbu"), "sugarcane_bagasse"),
            (("banana", "vazhai", "stem"), "banana_stem"),
            (("groundnut", "peanut", "kadalai"), "groundnut_shell"),
            (("maize", "corn", "cob"), "maize_cob"),
            (("straw", "vaikkol", "paddy"), "paddy_straw"),
        ]
        matched = "coconut_husk"
        for keywords, key in mapping:
            if any(kw in hint for kw in keywords):
                matched = key
                break

        return VisionScanOutput(
            material_key=matched,
            confidence=88.5,
            quality_suggestion=(
                "Demo fallback classification: Keep material sun-dried (<15% moisture) "
                "and sorted from soil/stones for better buyer pricing."
            ),
            is_demo_fallback=True,
            fallback_reason=reason,
            raw_response={"mode": "demo_fallback", "hint": filename_hint},
        )
