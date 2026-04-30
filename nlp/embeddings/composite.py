"""
Composite Embedding Builder
Concatenates text vector (384d) + product one-hot + sector one-hot + geography one-hot
L2-normalises the result for FAISS cosine similarity search.
"""

import numpy as np
from typing import Optional
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Vocabulary for one-hot encoding — must match synthetic data generator
PRODUCT_CATEGORIES = [
    "Cat_A_Valves", "Cat_B_Flanges", "Cat_C_Pipework",
    "Cat_D_Control_Systems", "Cat_E_Electrical", "Cat_F_Instrumentation",
    "Cat_G_Structural", "Cat_H_Mechanical",
]

SECTORS = [
    "oil_and_gas", "power", "infrastructure", "petrochemical",
    "water_treatment", "mining", "manufacturing", "defence", "refinery",
]

REGIONS = [
    "North_India", "South_India", "East_India", "West_India",
    "Middle_East", "Southeast_Asia", "Europe", "Africa",
]

TEXT_DIM     = 384
PRODUCT_DIM  = len(PRODUCT_CATEGORIES)
SECTOR_DIM   = len(SECTORS)
GEOGRAPHY_DIM = len(REGIONS)
TOTAL_DIM    = TEXT_DIM + PRODUCT_DIM + SECTOR_DIM + GEOGRAPHY_DIM  # ~405


_embedding_model = None


def _get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedding_model


def _text_vector(text: str) -> np.ndarray:
    model = _get_embedding_model()
    vec = model.encode(text, normalize_embeddings=True)
    return vec.astype(np.float32)


def _one_hot(value: Optional[str], vocab: list) -> np.ndarray:
    vec = np.zeros(len(vocab), dtype=np.float32)
    if value is not None:
        # Normalise — try exact match first, then case-insensitive
        for i, v in enumerate(vocab):
            if v == value or v.lower() == value.lower().replace(" ", "_"):
                vec[i] = 1.0
                break
    return vec


def build_composite_vector(
    description: str,
    product_category: Optional[str] = None,
    sector: Optional[str] = None,
    region: Optional[str] = None,
) -> np.ndarray:
    """
    Build and L2-normalise composite vector.
    Total dim: 384 + 8 + 9 + 8 = 409
    """
    text_vec      = _text_vector(description)
    product_vec   = _one_hot(product_category, PRODUCT_CATEGORIES)
    sector_vec    = _one_hot(sector, SECTORS)
    geography_vec = _one_hot(region, REGIONS)

    composite = np.concatenate([text_vec, product_vec, sector_vec, geography_vec])

    # L2 normalise
    norm = np.linalg.norm(composite)
    if norm > 0:
        composite = composite / norm

    return composite.astype(np.float32)


def get_total_dim() -> int:
    return TOTAL_DIM


if __name__ == "__main__":
    vec = build_composite_vector(
        description="Supply 200 units of galvanised steel flanges for EPC contractor in Rajasthan",
        product_category="Cat_B_Flanges",
        sector="oil_and_gas",
        region="North_India",
    )
    print(f"Vector shape: {vec.shape}")
    print(f"Vector norm: {np.linalg.norm(vec):.6f}")
    print(f"First 5 values: {vec[:5]}")
    print(f"Expected dim: {TOTAL_DIM}")