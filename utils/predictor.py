import json
import os
from pathlib import Path

import numpy as np
from tensorflow import keras

from .preprocessing import IMG_SIZE, preprocess_image


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_MODEL_PATH = PROJECT_ROOT / "model" / "best_cnn_optimized_v4.keras"
DEFAULT_CLASS_NAMES_PATH = PROJECT_ROOT / "model" / "class_names_v4.json"
DEFAULT_CONFIDENCE_CONFIG_PATH = PROJECT_ROOT / "model" / "confidence_config_v4.json"
DEFAULT_MODEL_VERSION = "model_4_v4_enhanced_cnn"

# Legacy backup paths (preserved for rollback via env vars)
LEGACY_V1_MODEL_PATH = PROJECT_ROOT / "model" / "best_cnn_optimized.keras"
LEGACY_V1_CLASS_NAMES_PATH = PROJECT_ROOT / "model" / "class_names.json"
LEGACY_V2_MODEL_PATH = PROJECT_ROOT / "model" / "best_cnn_optimized_v2.keras"
LEGACY_V2_CLASS_NAMES_PATH = PROJECT_ROOT / "model" / "class_names_v2.json"


def _resolve_config_path(env_var: str, default_path: Path) -> Path:
    raw = os.getenv(env_var, "").strip()
    if not raw:
        return default_path
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return candidate


MODEL_PATH = _resolve_config_path("PLANT_MODEL_PATH", DEFAULT_MODEL_PATH)
CLASS_NAMES_PATH = _resolve_config_path("PLANT_CLASS_NAMES_PATH", DEFAULT_CLASS_NAMES_PATH)
CONFIDENCE_CONFIG_PATH = _resolve_config_path("PLANT_CONFIDENCE_CONFIG_PATH", DEFAULT_CONFIDENCE_CONFIG_PATH)


class PlantPredictor:

    def __init__(self, model_path=None, class_names_path=None, confidence_config_path=None, model_version=None):
        self.model_path = Path(model_path) if model_path else _resolve_config_path("PLANT_MODEL_PATH", DEFAULT_MODEL_PATH)
        self.class_names_path = Path(class_names_path) if class_names_path else _resolve_config_path("PLANT_CLASS_NAMES_PATH", DEFAULT_CLASS_NAMES_PATH)
        self.confidence_config_path = (
            Path(confidence_config_path)
            if confidence_config_path
            else _resolve_config_path("PLANT_CONFIDENCE_CONFIG_PATH", DEFAULT_CONFIDENCE_CONFIG_PATH)
        )

        # Load confidence configuration (if present)
        self.confidence_config = {}
        if self.confidence_config_path.exists():
            with open(self.confidence_config_path, "r", encoding="utf-8") as cfg_file:
                self.confidence_config = json.load(cfg_file)

        self.high_confidence_threshold = float(self.confidence_config.get("high_confidence_threshold", 0.85))
        self.low_confidence_threshold = float(self.confidence_config.get("low_confidence_threshold", 0.60))
        self.top_k = int(self.confidence_config.get("top_k_predictions", 3))
        self.non_plant_rejection_verified = bool(self.confidence_config.get("non_plant_rejection_verified", False))

        self.model_version = (
            model_version
            or os.getenv("PLANT_MODEL_VERSION", "").strip()
            or self.confidence_config.get("model_version")
            or DEFAULT_MODEL_VERSION
        )

        if not self.class_names_path.exists():
            raise FileNotFoundError(f"Class names file not found: {self.class_names_path}")

        if not self.model_path.exists():
            raise FileNotFoundError(f"Model file not found: {self.model_path}")

        with open(self.class_names_path, "r", encoding="utf-8") as file:
            self.class_names = json.load(file)

        if not isinstance(self.class_names, list) or len(self.class_names) == 0:
            raise ValueError(f"Invalid class names list in {self.class_names_path}")

        self.num_classes = len(self.class_names)

        cfg_classes = self.confidence_config.get("total_classes")
        if cfg_classes is not None and int(cfg_classes) != self.num_classes:
            raise ValueError(
                f"Confidence config total_classes ({cfg_classes}) does not match "
                f"class mapping length ({self.num_classes}) in {self.class_names_path}"
            )

        # Load model once without recompiling (inference only)
        self.model = keras.models.load_model(
            str(self.model_path),
            compile=False
        )

        output_shape = self.model.output_shape
        if isinstance(output_shape, list):
            output_dim = int(output_shape[0][-1])
        else:
            output_dim = int(output_shape[-1])

        if output_dim != self.num_classes:
            raise ValueError(
                f"Model output dimension ({output_dim}) does not match "
                f"class mapping length ({self.num_classes}) in {self.class_names_path}"
            )

        # Derive expected (H, W) input shape from model when available
        input_shape = self.model.input_shape
        if isinstance(input_shape, (list, tuple)) and len(input_shape) >= 3 and input_shape[1] and input_shape[2]:
            self.img_size = (int(input_shape[1]), int(input_shape[2]))
        else:
            self.img_size = IMG_SIZE

    def classify_confidence(self, probability: float) -> str:
        if probability >= self.high_confidence_threshold:
            return "high"
        if probability >= self.low_confidence_threshold:
            return "medium"
        return "low"

    def predict(self, image_path, top_k=None):
        effective_top_k = self.top_k if top_k is None else int(top_k)
        if not 1 <= effective_top_k <= self.num_classes:
            raise ValueError(f"top_k must be between 1 and {self.num_classes}")

        image = preprocess_image(image_path, img_size=self.img_size)

        probabilities = np.asarray(
            self.model.predict(image, verbose=0)[0],
            dtype=np.float64
        )

        top_indices = np.argsort(probabilities)[::-1][:effective_top_k]

        predictions = [
            {
                "plant_name": self.class_names[int(index)],
                "confidence": round(float(probabilities[int(index)]) * 100.0, 2),
            }
            for index in top_indices
        ]

        top_probability = float(probabilities[int(top_indices[0])])
        confidence_level = self.classify_confidence(top_probability)

        return {
            "predicted_plant": predictions[0]["plant_name"],
            "confidence": predictions[0]["confidence"],
            "confidence_level": confidence_level,
            "high_confidence_threshold": self.high_confidence_threshold,
            "low_confidence_threshold": self.low_confidence_threshold,
            "top_predictions": predictions,
            "is_supported_plant": True,
            "rejection_reason": None,
            "ood_score": None,
            "plant_gate_score": None,
            "model_version": self.model_version,
            "total_classes": self.num_classes,
        }
