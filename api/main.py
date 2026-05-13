import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import yaml

load_dotenv()

# Load app config
with open("config/app.yaml") as f:
    app_config = yaml.safe_load(f)

logging.basicConfig(
    level=getattr(logging, app_config.get("log_level", "INFO")),
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
)
logger = logging.getLogger("idss")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — preload models and FAISS index
    logger.info("IDSS API starting up...")
    from api.dependencies.models import (
        get_m1_models, get_m2_models, get_m3_model,
        get_m4_model, get_faiss_index, get_sentence_transformer,
    )
    get_m1_models()
    get_m2_models()
    get_m3_model()
    get_m4_model()
    index, meta = get_faiss_index()
    if index is not None:
        logger.info(f"FAISS index loaded — {index.ntotal} vectors")
    else:
        logger.warning("FAISS index not found — keyword fallback will be used")
    logger.info("Loading sentence transformer...")
    get_sentence_transformer()                          # ← the missing line
    logger.info("IDSS API ready")
    yield
    # Shutdown
    logger.info("IDSS API shutting down")


app = FastAPI(
    title="IDSS — Intelligent Decision Support System",
    version="1.0.0",
    description="AI-powered project cost estimation and risk analysis",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from api.routers import analyse, similar, override, history, health, admin

app.include_router(health.router,    tags=["Health"])
app.include_router(analyse.router,   tags=["Pipeline"])
app.include_router(similar.router,   tags=["Retrieval"])
app.include_router(override.router,  tags=["Overrides"])
app.include_router(history.router,   tags=["History"])
app.include_router(admin.router,     tags=["Admin"])