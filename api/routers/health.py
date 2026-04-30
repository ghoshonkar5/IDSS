from fastapi import APIRouter
from api.dependencies.models import get_faiss_index
import os

router = APIRouter()


@router.get("/health")
def health_check():
    index, _ = get_faiss_index()
    return {
        "status": "ok",
        "model_version": os.getenv("CURRENT_MODEL_VERSION", "v1"),
        "db_path": os.getenv("DB_PATH", "data/idss.db"),
        "faiss_index_size": index.ntotal if index else 0,
    }