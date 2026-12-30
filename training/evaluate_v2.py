"""Evaluate already-trained PlantID v2 artifacts in model/v2/ without retraining."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, log_loss, top_k_accuracy_score
from tensorflow import keras

from audit.common import find_project_root, load_class_names
from audit.phase7_8_external_and_calibration import _collect_external_images, _compute_calibration_metrics
from training.train_v2 import _l2_normalize, _make_dataset, _softmax_np
import utils.predictor as _predictor_mod


def _evaluate_external_folders(
    root: Path,
    predictor: Any,
    out_dir: Path,
) -> dict[str, Any]:
    """Evaluate verified external, non-plant, and unsupported-plant datasets using PlantPredictor."""
    folders = {
        "supported_external": root / "dataset" / "external_test_dataset",
        "non_plant_ood": root / "dataset" / "non_plant_test_dataset",
        "unsupported_plant_ood": root / "dataset" / "unsupported_plant_test_dataset",
    }
    items: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    for grp, folder in folders.items():
        found = _collect_external_images(folder, grp)
        counts[grp] = len(found)
        items.extend(found)

    if not items:
        return {"status": "no_external_images_available", "folder_counts": counts}

    rows = []
    for item in items:
        res = predictor.predict(item["image_path"], top_k=3)
        rows.append(
            {
                **item,
                "predicted_plant": res["predicted_plant"],
                "confidence": res["confidence"],
                "is_supported_plant": res.get("is_supported_plant", True),
                "rejection_reason": res.get("rejection_reason"),
                "plant_gate_score": res.get("plant_gate_score"),
                "ood_score": res.get("ood_score"),
            }
        )
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "v2_external_evaluation.csv", index=False)

    non_plant = df[df["dataset_group"] == "non_plant_ood"]
    unsupported = df[df["dataset_group"] == "unsupported_plant_ood"]
    supported = df[df["dataset_group"] == "supported_external"]
    return {
        "status": "completed",
        "folder_counts": counts,
        "supported_accuracy_pct": (
            round(float((supported["predicted_plant"] == supported["ground_truth_label"]).mean() * 100.0), 2)
            if len(supported)
            else None
        ),
        "non_plant_rejection_rate_pct": (
            round(float((~non_plant["is_supported_plant"]).mean() * 100.0), 2) if len(non_plant) else None
        ),
        "unsupported_plant_rejection_rate_pct": (
            round(float((~unsupported["is_supported_plant"]).mean() * 100.0), 2)
            if len(unsupported)
            else None
        ),
    }


def evaluate_saved_v2(project_root: Path | None = None) -> dict[str, Any]:
    """Evaluate saved model/v2/ artifacts on clean test split and external folders."""
    root = find_project_root(project_root)
    class_names = load_class_names(root)
    num_classes = len(class_names)

    clean_dir = root / "results" / "v2_clean"
    v2_dir = root / "model" / "v2"

    with open(clean_dir / "split_audit_summary.json", "r", encoding="utf-8") as handle:
        split_summary = json.load(handle)
    with open(v2_dir / "calibration_and_ood.json", "r", encoding="utf-8") as handle:
        cal_config = json.load(handle)

    stats_arrays = dict(np.load(str(v2_dir / "ood_stats.npz")))
    core_classifier = keras.models.load_model(str(v2_dir / "plant_classifier_v2.keras"), compile=False)
    imagenet_gate = keras.models.load_model(str(v2_dir / "imagenet_gate_v2.keras"), compile=False)

    test_df = pd.read_csv(clean_dir / "test_split_clean.csv")
    test_y = test_df["label"].to_numpy(dtype=np.int64)
    test_ds = _make_dataset(test_df["image_path"].tolist(), test_y, num_classes, training=False)

    raw_out = core_classifier.predict(test_ds, verbose=0)
    importlib.reload(_predictor_mod)
    test_probs_raw, test_logits, _ = _predictor_mod.unpack_v2_batch_outputs(core_classifier, raw_out)

    test_probs_cal = _softmax_np(test_logits, cal_config["temperature"])
    test_pred = np.argmax(test_probs_cal, axis=1)

    all_labels = list(range(num_classes))
    test_cal_before, _ = _compute_calibration_metrics(test_probs_raw, test_y, num_classes)
    test_cal_after, _ = _compute_calibration_metrics(test_probs_cal, test_y, num_classes)

    test_gate_feats = _l2_normalize(imagenet_gate.predict(test_ds, verbose=0))
    test_gate_cos = np.max(test_gate_feats @ stats_arrays["gate_class_centroids"].T, axis=1)
    test_gate_diff = test_gate_feats - stats_arrays["gate_global_centroid"]
    test_gate_mahal = np.sqrt(
        np.maximum(np.sum((test_gate_diff @ stats_arrays["gate_precision"]) * test_gate_diff, axis=1), 0.0)
    )
    gate_pass = (
        (test_gate_cos >= cal_config["plant_gate"]["gate_min_class_cosine"])
        & (test_gate_mahal <= cal_config["plant_gate"]["gate_max_mahalanobis"])
    )

    predictor = _predictor_mod.PlantPredictor()
    ext_eval_summary = _evaluate_external_folders(root, predictor, clean_dir)

    report = {
        "split_summary": split_summary,
        "predictor_model_version": predictor.model_version,
        "test_clean_n": int(len(test_y)),
        "test_accuracy_pct": round(float(accuracy_score(test_y, test_pred) * 100.0), 4),
        "test_top3_accuracy_pct": round(
            float(top_k_accuracy_score(test_y, test_probs_cal, k=3, labels=all_labels) * 100.0), 4
        ),
        "test_balanced_accuracy_pct": round(float(balanced_accuracy_score(test_y, test_pred) * 100.0), 4),
        "test_macro_f1": round(float(f1_score(test_y, test_pred, average="macro", zero_division=0)), 6),
        "test_loss_calibrated": round(
            float(log_loss(test_y, np.clip(test_probs_cal, 1e-7, 1.0 - 1e-7), labels=all_labels)), 6
        ),
        "test_plant_gate_pass_rate_pct": round(float(np.mean(gate_pass) * 100.0), 2),
        "test_calibration_before_temp_scaling": test_cal_before,
        "test_calibration_after_temp_scaling": test_cal_after,
        "external_evaluation": ext_eval_summary,
    }
    with open(clean_dir / "v2_evaluation_report.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    evaluate_saved_v2()
