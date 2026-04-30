"""
NLP Layer 1 — Rule-Based EntityRuler
Zero latency, fully offline, deterministic.
Loads patterns from patterns.jsonl and gazetteer .txt files.
"""

import os
import json
import spacy
from spacy.language import Language

_ruler_cache = None


def _load_gazetteer(filename: str) -> list:
    path = os.path.join(
        os.path.dirname(__file__), "gazetteer", filename
    )
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def _build_gazetteer_patterns() -> list:
    patterns = []

    currencies = _load_gazetteer("currency_codes.txt")
    for c in currencies:
        patterns.append({"label": "CURRENCY", "pattern": c})

    products = _load_gazetteer("product_categories.txt")
    for p in products:
        patterns.append({"label": "PRODUCT_CODE", "pattern": p})
        patterns.append({"label": "PRODUCT_CODE", "pattern": p.replace("_", " ")})

    regions = _load_gazetteer("regions.txt")
    for r in regions:
        patterns.append({"label": "LOCATION", "pattern": r})
        patterns.append({"label": "LOCATION", "pattern": r.replace("_", " ")})

    standards = _load_gazetteer("standards.txt")
    for s in standards:
        patterns.append({"label": "STANDARD", "pattern": s})

    stages = _load_gazetteer("sales_stages.txt")
    for st in stages:
        patterns.append({"label": "SALES_STAGE", "pattern": st})

    return patterns


def _load_jsonl_patterns() -> list:
    path = os.path.join(os.path.dirname(__file__), "patterns.jsonl")
    patterns = []
    if not os.path.exists(path):
        return patterns
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                patterns.append(json.loads(line))
    return patterns


def get_ruler() -> Language:
    global _ruler_cache
    if _ruler_cache is not None:
        return _ruler_cache

    nlp = spacy.load("en_core_web_trf")
    
    # Remove existing NER so our ruler takes priority
    if "ner" in nlp.pipe_names:
        nlp.remove_pipe("ner")
    
    ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True})

    jsonl_patterns = _load_jsonl_patterns()
    gazetteer_patterns = _build_gazetteer_patterns()
    all_patterns = jsonl_patterns + gazetteer_patterns

    ruler.add_patterns(all_patterns)
    _ruler_cache = nlp
    return nlp


def extract_entities(text: str) -> dict:
    """
    Run Layer 1 on text. Returns dict of entity_label -> list of matched strings.
    """
    nlp = get_ruler()
    doc = nlp(text)

    entities = {}
    for ent in doc.ents:
        label = ent.label_
        if label not in entities:
            entities[label] = []
        if ent.text not in entities[label]:
            entities[label].append(ent.text)

    return entities


if __name__ == "__main__":
    # Quick test
    test = (
        "Supply and install 200 units of galvanised steel flanges for an EPC contractor "
        "at a refinery site in Rajasthan, delivery within 14 weeks, INR billing, "
        "compliance with ASME B16.5 and API 600 mandatory. FAT required at factory."
    )
    result = extract_entities(test)
    print("Layer 1 entities:")
    for label, values in sorted(result.items()):
        print(f"  {label}: {values}")