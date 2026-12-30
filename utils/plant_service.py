import logging
import time

from .non_plant_gate import NonPlantGate
from .predictor import PlantPredictor
from .vision_verifier import VisionVerifier
from database.plant_repository import get_plant_by_class

logger = logging.getLogger(__name__)


class PlantService:

    def __init__(self):

        self.predictor = PlantPredictor()
        self.non_plant_gate = NonPlantGate()
        self.vision_verifier = VisionVerifier(self.predictor.class_names)

    def _safe_db_lookup(self, class_name: str):
        try:
            return get_plant_by_class(class_name)
        except Exception as exc:
            logger.warning("Botanical DB lookup unavailable during prediction: %s", type(exc).__name__)
            return None

    def identify_plant(self, image_path, top_k=None):

        # Fast-path: if Gemini Vision is active in "always" mode, run it directly
        # for Google Lens-level open-world accuracy (logos, text, humans, wide/stock leaves).
        vision_already_tried = False
        if self.vision_verifier.should_verify() and self.vision_verifier.mode == "always":
            vision_already_tried = True
            t0 = time.monotonic()
            vision = self.vision_verifier.analyze(image_path)
            print(f"[predict] vision_verifier took {time.monotonic() - t0:.2f}s (ok={vision is not None})", flush=True)
            if vision is not None:
                return self._build_vision_response(vision)

        # Local pipeline: MobileNetV2 non-plant gate + Model 4 V4 CNN
        t1 = time.monotonic()
        gate = self.non_plant_gate.check(image_path)
        print(f"[predict] non_plant_gate took {time.monotonic() - t1:.2f}s (ok={gate['is_plant_candidate']})", flush=True)
        local_supported = bool(gate["is_plant_candidate"])

        if not local_supported:
            local_result = {
                "predicted_plant": "Unsupported / Non-Plant Input",
                "confidence": 0.0,
                "confidence_level": "low",
                "high_confidence_threshold": self.predictor.high_confidence_threshold,
                "low_confidence_threshold": self.predictor.low_confidence_threshold,
                "top_predictions": [],
                "plant_information": None,
                "is_supported_plant": False,
                "rejection_reason": gate["rejection_reason"] or "non_plant_or_unrelated",
                "ood_score": None,
                "plant_gate_score": gate["gate_score"],
                "model_version": self.predictor.model_version,
                "total_classes": self.predictor.num_classes,
                "ai_reasoning": None,
                "vision_provider": "local_gate",
            }
        else:
            prediction = self.predictor.predict(image_path, top_k=top_k)
            is_supported = prediction.get("is_supported_plant", True)
            confidence_level = prediction.get("confidence_level", "high")
            class_name = prediction["predicted_plant"]

            plant_information = (
                self._safe_db_lookup(class_name)
                if is_supported and confidence_level in ("high", "medium")
                else None
            )

            local_result = {
                "predicted_plant": class_name,
                "confidence": prediction["confidence"],
                "confidence_level": confidence_level,
                "high_confidence_threshold": prediction.get("high_confidence_threshold"),
                "low_confidence_threshold": prediction.get("low_confidence_threshold"),
                "top_predictions": prediction["top_predictions"],
                "plant_information": plant_information,
                "is_supported_plant": is_supported,
                "rejection_reason": prediction.get("rejection_reason"),
                "ood_score": prediction.get("ood_score"),
                "plant_gate_score": gate["gate_score"],
                "model_version": prediction.get("model_version", self.predictor.model_version),
                "total_classes": prediction.get("total_classes", self.predictor.num_classes),
                "ai_reasoning": None,
                "vision_provider": self.predictor.model_version,
            }

        # Hybrid / fallback Gemini Vision verification (avoid duplicate call if already tried)
        if not vision_already_tried and self.vision_verifier.should_verify(
            local_confidence_level=local_result["confidence_level"],
            local_supported=local_result["is_supported_plant"],
        ):
            vision = self.vision_verifier.analyze(image_path)
            if vision is not None:
                return self._build_vision_response(vision)

        return local_result

    def _build_vision_response(self, vision: dict) -> dict:
        high_th = self.predictor.high_confidence_threshold
        low_th = self.predictor.low_confidence_threshold
        conf = float(vision["confidence"])
        conf_level = self.predictor.classify_confidence(conf / 100.0)
        provider_label = f"hybrid_{vision['model']}"

        if not vision["is_plant"]:
            return {
                "predicted_plant": "Unsupported / Non-Plant Input",
                "confidence": conf,
                "confidence_level": "low",
                "high_confidence_threshold": high_th,
                "low_confidence_threshold": low_th,
                "top_predictions": [],
                "plant_information": None,
                "is_supported_plant": False,
                "rejection_reason": "non_plant_or_unrelated",
                "ood_score": None,
                "plant_gate_score": None,
                "model_version": provider_label,
                "total_classes": self.predictor.num_classes,
                "ai_reasoning": vision.get("reason"),
                "vision_provider": provider_label,
            }

        if not vision["is_supported_class"] or not vision["matched_class"]:
            display = vision.get("common_name") or vision.get("scientific_name") or "Unsupported Plant Species"
            return {
                "predicted_plant": display,
                "confidence": conf,
                "confidence_level": "low",
                "high_confidence_threshold": high_th,
                "low_confidence_threshold": low_th,
                "top_predictions": vision.get("top_candidates") or [],
                "plant_information": None,
                "is_supported_plant": False,
                "rejection_reason": "unsupported_or_uncertain_plant",
                "ood_score": None,
                "plant_gate_score": None,
                "model_version": provider_label,
                "total_classes": self.predictor.num_classes,
                "ai_reasoning": vision.get("reason"),
                "vision_provider": provider_label,
            }

        class_name = vision["matched_class"]
        db_record = self._safe_db_lookup(class_name)
        plant_info = dict(db_record) if db_record else {"class_name": class_name}
        if not (plant_info.get("common_name") or "").strip() and vision.get("common_name"):
            plant_info["common_name"] = vision["common_name"]
        if not (plant_info.get("scientific_name") or "").strip() and vision.get("scientific_name"):
            plant_info["scientific_name"] = vision["scientific_name"]

        top_preds = vision.get("top_candidates") or [{"plant_name": class_name, "confidence": conf}]
        if top_preds[0]["plant_name"] != class_name:
            top_preds = [{"plant_name": class_name, "confidence": conf}] + [
                p for p in top_preds if p["plant_name"] != class_name
            ][:2]

        return {
            "predicted_plant": class_name,
            "confidence": conf,
            "confidence_level": conf_level,
            "high_confidence_threshold": high_th,
            "low_confidence_threshold": low_th,
            "top_predictions": top_preds,
            "plant_information": plant_info,
            "is_supported_plant": True,
            "rejection_reason": None,
            "ood_score": None,
            "plant_gate_score": None,
            "model_version": provider_label,
            "total_classes": self.predictor.num_classes,
            "ai_reasoning": vision.get("reason"),
            "vision_provider": provider_label,
        }
