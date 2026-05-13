"""
NLP Layer 3 — Gemini API Fallback
Uses google-genai (new SDK). Requires GEMINI_API_KEY in .env.
Free tier: https://aistudio.google.com/app/apikey
"""

import os
import json
import logging
from typing import Optional

logger = logging.getLogger("idss.nlp.layer3")

ENTITY_CLASSES = [
    "PRODUCT_CODE", "QUANTITY", "MATERIAL", "CURRENCY", "CURRENCY_AMOUNT",
    "FX_RATE", "LOCATION", "DEADLINE", "COMPLEXITY", "SECTOR",
    "CLIENT_TYPE", "SCOPE_CHANGE", "CURRENCY_RISK", "STANDARD",
    "MILESTONE", "SALES_STAGE",
]

SYSTEM_PROMPT = """You are an entity extraction engine for industrial engineering project descriptions.
Extract entities from the text and return ONLY a valid JSON object.
No preamble, no explanation, no markdown. Just the JSON.

Entity classes to extract:
- PRODUCT_CODE: specific product model numbers or codes
- QUANTITY: numeric quantities with units (e.g. "200 units", "5 tonnes")
- MATERIAL: material specifications (e.g. "galvanised steel", "stainless 316L")
- CURRENCY: currency codes or symbols (INR, USD, EUR, GBP, CNY)
- CURRENCY_AMOUNT: monetary values with currency (e.g. "Rs. 50 lakh", "USD 200,000")
- FX_RATE: exchange rate mentions (e.g. "at 83.5", "at current rate")
- LOCATION: geographic regions (e.g. "Rajasthan", "Middle East", "North India")
- DEADLINE: time-based deadlines (e.g. "14 weeks", "by March 2026")
- COMPLEXITY: project complexity signals (e.g. "high complexity", "standard scope")
- SECTOR: industry sector (e.g. "oil and gas", "power", "infrastructure")
- CLIENT_TYPE: client category (e.g. "EPC contractor", "Government", "OEM")
- SCOPE_CHANGE: scope change signals (e.g. "additional scope", "scope reduction")
- CURRENCY_RISK: FX risk signals (e.g. "hedging required", "FX exposure")
- STANDARD: technical standards (e.g. "ISO 9001", "ASME B16.5", "API 600")
- MILESTONE: project milestones (e.g. "FAT", "delivery", "commissioning", "PO")
- SALES_STAGE: sales stage (e.g. "Proposal", "Negotiation", "Qualified")

Return format: {"ENTITY_CLASS": ["value1", "value2"], ...}
Only include classes where at least one entity was found.
Return ONLY the JSON object, nothing else."""


def _load_examples(examples_path: str) -> list:
    if not os.path.exists(examples_path):
        return []
    try:
        import yaml
        with open(examples_path, encoding="utf-8") as f:
            return yaml.safe_load(f) or []
    except Exception:
        return []


def _build_prompt(text: str, examples: list) -> str:
    parts = [SYSTEM_PROMPT, ""]
    for ex in examples[:6]:
        parts.append(f"Input: {ex.get('input', '')}")
        parts.append(f"Output: {json.dumps(ex.get('output', {}))}")
        parts.append("")
    parts.append(f"Input: {text}")
    parts.append("Output:")
    return "\n".join(parts)


def extract_entities_layer3(
    text: str,
    examples_path: str = "nlp/layer3_api/examples.yaml",
    max_retries: int = 2,
    timeout_seconds: int = 10,
) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key == "your-gemini-api-key-here":
        logger.info("Layer 3 skipped — no Gemini API key configured")
        return {"entities": {}, "available": False, "reason": "no_api_key"}

    try:
        from google import genai
        from google.genai import types

        client   = genai.Client(api_key=api_key)
        examples = _load_examples(examples_path)
        prompt   = _build_prompt(text, examples)

        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=500,
                    ),
                )
                raw = response.text.strip()
                raw = raw.replace("```json", "").replace("```", "").strip()

                entities = json.loads(raw)

                validated = {}
                for cls in ENTITY_CLASSES:
                    if cls in entities and isinstance(entities[cls], list):
                        validated[cls] = entities[cls]

                logger.info(f"Layer 3 (Gemini) extracted {len(validated)} entity classes")
                return {"entities": validated, "available": True}

            except json.JSONDecodeError as e:
                logger.warning(f"Layer 3 JSON parse error (attempt {attempt+1}): {e}")
                continue

    except Exception as e:
        logger.warning(f"Layer 3 Gemini API error: {e}")
        return {"entities": {}, "available": False, "reason": "nlp_l3_api_error"}

    return {"entities": {}, "available": False, "reason": "nlp_l3_max_retries"}