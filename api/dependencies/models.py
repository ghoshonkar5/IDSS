import os
import joblib
from dotenv import load_dotenv

load_dotenv()

MODELS_DIR = os.getenv("MODELS_DIR", "models")
CURRENT_VERSION = os.getenv("CURRENT_MODEL_VERSION", "v1")

_model_cache = {}
_sentence_transformer = None


def _model_path(filename: str) -> str:
    return os.path.join(MODELS_DIR, CURRENT_VERSION, filename)


def load_model(filename: str):
    if filename not in _model_cache:
        path = _model_path(filename)
        if os.path.exists(path):
            _model_cache[filename] = joblib.load(path)
        else:
            _model_cache[filename] = None
    return _model_cache[filename]


def get_m1_models():
    return {
        "materials": load_model("m1_cost_materials.pkl"),
        "labour":    load_model("m1_cost_labour.pkl"),
        "logistics": load_model("m1_cost_logistics.pkl"),
        "overhead":  load_model("m1_cost_overhead.pkl"),
    }


def get_m2_models():
    return {
        "po_confirmed": load_model("m2_cashflow_po.pkl"),
        "likely":       load_model("m2_cashflow_likely.pkl"),
    }


def get_m3_model():
    return load_model("m3_margin.pkl")


def get_m4_model():
    return load_model("m4_risk.pkl")


def get_faiss_index():
    import faiss
    import pickle
    index_path = _model_path("faiss.index")
    meta_path  = _model_path("faiss_metadata.pkl")
    if os.path.exists(index_path) and os.path.exists(meta_path):
        index = faiss.read_index(index_path)
        with open(meta_path, "rb") as f:
            metadata = pickle.load(f)
        return index, metadata
    return None, None


def get_sentence_transformer():
    global _sentence_transformer
    if _sentence_transformer is None:
        from sentence_transformers import SentenceTransformer
        _sentence_transformer = SentenceTransformer("all-MiniLM-L6-v2")
    return _sentence_transformer


def clear_cache():
    _model_cache.clear()
    global _sentence_transformer
    _sentence_transformer = None