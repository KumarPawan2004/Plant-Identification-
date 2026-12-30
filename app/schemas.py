from pydantic import BaseModel
from typing import Any


class PredictionItem(BaseModel):

    plant_name: str
    confidence: float


class PredictionResponse(BaseModel):

    predicted_plant: str

    confidence: float

    top_predictions: list[PredictionItem]

    plant_information: dict[str, Any] | None = None

    warning: str

    is_supported_plant: bool = True

    rejection_reason: str | None = None

    ood_score: float | None = None

    plant_gate_score: float | None = None

    model_version: str = "model_4_v4_enhanced_cnn"

    total_classes: int | None = None

    confidence_level: str | None = None

    high_confidence_threshold: float | None = None

    low_confidence_threshold: float | None = None

    ai_reasoning: str | None = None

    vision_provider: str | None = None
