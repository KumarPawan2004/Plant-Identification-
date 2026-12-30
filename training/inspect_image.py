"""Inspect all PlantID v2 gate, OOD, calibration, and ImageNet scores for a specific image."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from tensorflow import keras

from utils.preprocessing import preprocess_image_v2
from utils.predictor import PlantPredictor, _l2_normalize, _temperature_softmax, unpack_v2_batch_outputs


def inspect_image(image_path: str) -> None:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    predictor = PlantPredictor()
    if not predictor.use_v2:
        print(json.dumps(predictor.predict(path, top_k=5), indent=2))
        return

    img = preprocess_image_v2(path)
    raw_out = predictor.model.predict(img, verbose=0)
    probs_raw, logits, emb_raw = unpack_v2_batch_outputs(predictor.model, raw_out)
    emb = _l2_normalize(emb_raw[0])

    temp = float(predictor.calibration_cfg["temperature"])
    probs_cal = _temperature_softmax(logits[0], temp)

    gate_feat = _l2_normalize(predictor.gate_model.predict(img, verbose=0)[0])
    gate_cos = float(np.max(predictor.ood_stats["gate_class_centroids"] @ gate_feat))
    diff = gate_feat - predictor.ood_stats["gate_global_centroid"]
    mahal = float(np.sqrt(max(float(diff @ predictor.ood_stats["gate_precision"] @ diff), 0.0)))

    ft_cos = float(np.max(predictor.ood_stats["ft_class_centroids"] @ emb))
    norm_entropy = float(
        -np.sum(probs_cal * np.log(np.clip(probs_cal, 1e-9, 1.0)))
        / np.log(float(len(predictor.class_names)))
    )

    top5_idx = np.argsort(probs_cal)[::-1][:5]
    top5 = [
        {"plant": predictor.class_names[i], "cal_conf_pct": round(float(probs_cal[i] * 100), 2)}
        for i in top5_idx
    ]

    # Check ImageNet-1k semantic labels if weights are cached locally
    imagenet_top5 = []
    try:
        inet_top = keras.applications.EfficientNetB0(include_top=True, weights="imagenet")
        inet_preds = inet_top.predict(img, verbose=0)
        decoded = keras.applications.efficientnet.decode_predictions(inet_preds, top=5)[0]
        imagenet_top5 = [{"label": label, "prob": round(float(prob), 4)} for _, label, prob in decoded]
    except Exception as exc:
        imagenet_top5 = [{"error": str(exc)}]

    report = {
        "image": str(path),
        "top5_predictions": top5,
        "plant_gate": {
            "gate_cos": round(gate_cos, 4),
            "threshold_min_cos": predictor.calibration_cfg["plant_gate"]["gate_min_class_cosine"],
            "pass_cos": gate_cos >= predictor.calibration_cfg["plant_gate"]["gate_min_class_cosine"],
            "gate_mahal": round(mahal, 4),
            "threshold_max_mahal": predictor.calibration_cfg["plant_gate"]["gate_max_mahalanobis"],
            "pass_mahal": mahal <= predictor.calibration_cfg["plant_gate"]["gate_max_mahalanobis"],
        },
        "species_ood": {
            "ft_cos": round(ft_cos, 4),
            "threshold_min_ft_cos": predictor.calibration_cfg["species_ood"]["ft_min_class_cosine"],
            "pass_ft_cos": ft_cos >= predictor.calibration_cfg["species_ood"]["ft_min_class_cosine"],
            "max_cal_conf": round(float(np.max(probs_cal)), 4),
            "norm_entropy": round(norm_entropy, 4),
        },
        "imagenet_top5": imagenet_top5,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python training/inspect_image.py <path-to-image>")
        sys.exit(1)
    inspect_image(sys.argv[1])
