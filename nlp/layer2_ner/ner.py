"""
NLP Layer 2 — spaCy Transformer NER
Fine-tuned model inference. Returns spans + confidence scores.
Cannot produce predictions until training data arrives from Tasmay.
"""

import os
import logging
from typing import Optional

logger = logging.getLogger("idss.nlp.layer2")

_model_cache = None


def get_layer2_model(model_path: str):
    global _model_cache
    if _model_cache is not None:
        return _model_cache
    if not os.path.exists(model_path):
        return None
    try:
        import spacy
        _model_cache = spacy.load(model_path)
        logger.info(f"Layer 2 model loaded from {model_path}")
        return _model_cache
    except Exception as e:
        logger.warning(f"Layer 2 model load failed: {e}")
        return None


def extract_entities_layer2(
    text: str,
    model_path: str,
    confidence_threshold: float = 0.72,
) -> dict:
    """
    Run Layer 2 NER on text.
    Returns dict with keys: entities, confidence, available
    """
    nlp = get_layer2_model(model_path)

    if nlp is None:
        return {
            "entities": {},
            "confidence": 0.0,
            "available": False,
            "reason": "model_not_trained",
        }

    try:
        doc = nlp(text)
        entities = {}
        scores = []

        for ent in doc.ents:
            label = ent.label_
            if label not in entities:
                entities[label] = []
            if ent.text not in entities[label]:
                entities[label].append(ent.text)
            if hasattr(ent, "kb_id_") and ent.kb_id_:
                try:
                    scores.append(float(ent.kb_id_))
                except ValueError:
                    pass

        confidence = sum(scores) / len(scores) if scores else 0.5

        return {
            "entities": entities,
            "confidence": confidence,
            "available": True,
        }

    except Exception as e:
        logger.warning(f"Layer 2 inference failed: {e}")
        return {
            "entities": {},
            "confidence": 0.0,
            "available": False,
            "reason": str(e),
        }