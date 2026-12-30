import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.routes import plants, prediction

from utils.plant_service import PlantService
from database.connection import get_connection


logger = logging.getLogger(__name__)


def _get_allowed_origins() -> list[str]:
    default_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
    extra = os.getenv("CORS_ORIGINS", "")
    if not extra.strip():
        return default_origins

    parsed = [origin.strip() for origin in extra.split(",") if origin.strip()]
    return list(dict.fromkeys(default_origins + parsed))


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Loading Plant Identification Model...")

    app.state.plant_service = PlantService()

    print("Model loaded successfully!")

    yield

    print("Shutting down application...")


app = FastAPI(

    title="Plant Identification API",

    description=(
        "AI-powered plant identification across medicinal, horticultural, and food crop species "
        "using a custom Optimized Sequential CNN and Supabase PostgreSQL"
    ),

    version="4.0.0",

    lifespan=lifespan
)


# CORS configuration
app.add_middleware(

    CORSMiddleware,

    allow_origins=_get_allowed_origins(),

    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$",

    allow_credentials=False,

    allow_methods=["GET", "POST", "OPTIONS"],

    allow_headers=["*"]
)


# Register routes
app.include_router(plants.router)

app.include_router(prediction.router)


@app.get("/", tags=["General"])
def home(request: Request):

    plant_service = getattr(request.app.state, "plant_service", None)
    predictor = getattr(plant_service, "predictor", None) if plant_service else None

    return {

        "message": "Welcome to Plant Identification API",

        "version": "4.0.0",

        "model": "Model 4 V4 — Enhanced CNN" if predictor is None else predictor.model_version,

        "model_version": predictor.model_version if predictor else None,

        "model_file": predictor.model_path.name if predictor else None,

        "input_shape": [predictor.img_size[0], predictor.img_size[1], 3] if predictor else [160, 160, 3],

        "total_classes": predictor.num_classes if predictor else None,

        "confidence_thresholds": {
            "high": predictor.high_confidence_threshold,
            "low": predictor.low_confidence_threshold,
        } if predictor else None,

        "documentation": "/docs"
    }


@app.get("/health", tags=["General"])
def health_check(request: Request):

    plant_service = getattr(request.app.state, "plant_service", None)
    if plant_service is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded"
        )

    predictor = plant_service.predictor
    gate = getattr(plant_service, "non_plant_gate", None)
    verifier = getattr(plant_service, "vision_verifier", None)
    model_meta = {
        "model": predictor.model_version,
        "model_file": predictor.model_path.name,
        "total_classes": predictor.num_classes,
        "input_shape": [predictor.img_size[0], predictor.img_size[1], 3],
        "confidence_thresholds": {
            "high": predictor.high_confidence_threshold,
            "low": predictor.low_confidence_threshold,
        },
        "non_plant_gate": gate.status if gate else "disabled",
        "vision_verifier": verifier.status if verifier else "disabled",
    }

    try:

        with get_connection() as connection:

            with connection.cursor() as cursor:

                cursor.execute("SELECT 1")

        return {

            "status": "healthy",

            "database": "connected",

            **model_meta,
        }

    except Exception:

        logger.warning("Health check database query failed; backend AI inference remains available")

        return {

            "status": "degraded",

            "database": "unavailable",

            **model_meta,
        }