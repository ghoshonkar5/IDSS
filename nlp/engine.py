"""
NLP Engine — Orchestrates all three layers with confidence gating.
Layer 1 always runs. Layer 2 runs if model exists. Layer 3 runs only
when layers disagree or confidence is below threshold.
"""

import os
import logging
import yaml
from typing import Optional

logger = logging.getLogger("idss.nlp.engine")


def _load_nlp_config() -> dict:
    try:
        with open("config/nlp.yaml") as f:
            return yaml.safe_load(f)
    except Exception:
        return {
            "layer2_confidence_threshold": 0.72,
            "layer3_max_retries": 2,
            "layer3_timeout_seconds": 10,
        }


def _merge_entities(l1: dict, l2: dict) -> dict:
    merged = dict(l1)
    for label, values in l2.items():
        if label not in merged:
            merged[label] = values
        else:
            for v in values:
                if v not in merged[label]:
                    merged[label].append(v)
    return merged


def _layers_agree(l1: dict, l2: dict, threshold: float = 0.8) -> bool:
    if not l1 or not l2:
        return True
    all_labels = set(l1.keys()) | set(l2.keys())
    if not all_labels:
        return True
    matches = sum(1 for lbl in all_labels if lbl in l1 and lbl in l2)
    return (matches / len(all_labels)) >= threshold


def extract(
    text: str,
    models_dir: str = "models",
    model_version: str = "v1",
) -> dict:
    cfg = _load_nlp_config()
    confidence_threshold = cfg.get("layer2_confidence_threshold", 0.72)
    l3_retries = cfg.get("layer3_max_retries", 2)
    l3_timeout = cfg.get("layer3_timeout_seconds", 10)

    layer2_model_path = os.path.join(models_dir, model_version, "nlp_layer2")
    examples_path = "nlp/layer3_api/examples.yaml"

    # Layer 1 — always runs
    from nlp.layer1_rules.ruler import extract_entities
    l1_entities = extract_entities(text)
    logger.debug(f"Layer 1: {list(l1_entities.keys())}")

    # Layer 2 — runs if model exists
    from nlp.layer2_ner.ner import extract_entities_layer2
    l2_result = extract_entities_layer2(text, layer2_model_path, confidence_threshold)
    l2_available = l2_result.get("available", False)
    l2_entities = l2_result.get("entities", {})
    l2_confidence = l2_result.get("confidence", 0.0)

    if not l2_available:
        logger.debug("Layer 2 not available — using Layer 1 only")
        return {
            "entities": l1_entities,
            "confidence": 0.5,
            "layers_used": ["layer1"],
            "fallback_flag": None,
        }

    # Check agreement and confidence
    agree = _layers_agree(l1_entities, l2_entities)
    confident = l2_confidence >= confidence_threshold

    if agree and confident:
        merged = _merge_entities(l1_entities, l2_entities)
        logger.debug(f"Layers 1+2 agree at confidence {l2_confidence:.2f}")
        return {
            "entities": merged,
            "confidence": l2_confidence,
            "layers_used": ["layer1", "layer2"],
            "fallback_flag": None,
        }

    # Layer 3 — invoked on disagreement or low confidence
    logger.info(f"Layer 3 triggered — agree={agree}, confidence={l2_confidence:.2f}")
    from nlp.layer3_api.fallback import extract_entities_layer3
    l3_result = extract_entities_layer3(
        text,
        examples_path=examples_path,
        max_retries=l3_retries,
        timeout_seconds=l3_timeout,
    )

    if l3_result.get("available"):
        merged = _merge_entities(l1_entities, l3_result["entities"])
        return {
            "entities": merged,
            "confidence": 0.85,
            "layers_used": ["layer1", "layer2", "layer3"],
            "fallback_flag": None,
        }
    else:
        merged = _merge_entities(l1_entities, l2_entities)
        flag = l3_result.get("reason", "nlp_l3_api_error")
        if not confident:
            flag = "nlp_l2_low_confidence"
        return {
            "entities": merged,
            "confidence": l2_confidence,
            "layers_used": ["layer1", "layer2"],
            "fallback_flag": flag,
        }