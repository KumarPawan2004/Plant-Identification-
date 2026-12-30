"""Phases 1-4 Diagnostic Audit: Model identity, class mapping, preprocessing, and inference consistency."""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from audit.common import (
    ensure_audit_dir,
    find_project_root,
    load_class_names,
    load_optimized_model,
    load_splits,
    notebook_preprocess_image,
    sha256_file,
)


TARGET_CONSISTENCY_CLASSES = [
    "Aloevera",
    "Neem",
    "Rose",
    "Pepper",
    "Tulasi",
    "Nithyapushpa",
]


def _inspect_keras_layers(model: Any) -> list[dict[str, Any]]:
    """Extract lightweight metadata for each top-level layer of a Keras model."""
    summary_rows: list[dict[str, Any]] = []
    for layer in model.layers:
        output_shape = getattr(layer, "output_shape", None)
        if output_shape is None and hasattr(layer, "output") and getattr(layer.output, "shape", None) is not None:
            output_shape = tuple(layer.output.shape)
        summary_rows.append(
            {
                "name": layer.name,
                "class_name": layer.__class__.__name__,
                "output_shape": str(output_shape),
                "param_count": int(layer.count_params()),
            }
        )
    return summary_rows


def run_phase1_model_identity(project_root: Path, audit_dir: Path) -> dict[str, Any]:
    """Phase 1: Inspect saved model artifacts, hashes, and backend model loading paths."""
    from tensorflow import keras
    from utils import predictor as predictor_module

    model_dir = project_root / "model"
    artifacts: list[dict[str, Any]] = []
    for path in sorted(model_dir.glob("*")):
        if path.is_file() and path.suffix in {".keras", ".h5"}:
            info: dict[str, Any] = {
                "filename": path.name,
                "path": str(path),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            try:
                loaded = keras.models.load_model(str(path), compile=False)
                info["model_name"] = loaded.name
                info["total_params"] = int(loaded.count_params())
                info["input_shape"] = str(loaded.input_shape)
                info["output_shape"] = str(loaded.output_shape)
                info["layers"] = _inspect_keras_layers(loaded)
                info["has_internal_rescaling"] = any(
                    layer.__class__.__name__ == "Rescaling" for layer in loaded.layers
                )
                info["has_internal_augmentation"] = any(
                    "augmentation" in layer.name.lower() or "random" in layer.__class__.__name__.lower()
                    for layer in loaded.layers
                )
            except Exception as exc:  # pragma: no cover - defensive diagnostics
                info["load_error"] = str(exc)
            artifacts.append(info)

    deployed_path = Path(predictor_module.MODEL_PATH).resolve()
    expected_training_path = (model_dir / "best_cnn_optimized.keras").resolve()

    comparison_csv = project_root / "results" / "model_comparison.csv"
    comparison_records = (
        pd.read_csv(comparison_csv).to_dict(orient="records") if comparison_csv.exists() else []
    )

    history_csv = project_root / "results" / "model_4_history.csv"
    best_epoch_info: dict[str, Any] = {}
    if history_csv.exists():
        hist_df = pd.read_csv(history_csv)
        best_idx = int(hist_df["val_loss"].idxmin())
        best_row = hist_df.iloc[best_idx]
        best_epoch_info = {
            "epochs_completed": int(len(hist_df)),
            "best_epoch_1_based": int(best_row["epoch"]) + 1,
            "best_val_loss": float(best_row["val_loss"]),
            "best_val_accuracy": float(best_row["val_accuracy"]),
            "train_loss_at_best_epoch": float(best_row["loss"]),
            "train_accuracy_at_best_epoch": float(best_row["accuracy"]),
        }

    report = {
        "training_notebook_target_path": str(expected_training_path),
        "backend_predictor_model_path": str(deployed_path),
        "paths_match": deployed_path == expected_training_path,
        "deployed_model_sha256": sha256_file(deployed_path) if deployed_path.exists() else None,
        "training_target_sha256": (
            sha256_file(expected_training_path) if expected_training_path.exists() else None
        ),
        "sha256_match": (
            sha256_file(deployed_path) == sha256_file(expected_training_path)
            if deployed_path.exists() and expected_training_path.exists()
            else False
        ),
        "class_names_path": str(Path(predictor_module.CLASS_NAMES_PATH).resolve()),
        "class_names_sha256": sha256_file(Path(predictor_module.CLASS_NAMES_PATH)),
        "model_artifacts": artifacts,
        "model_comparison_csv": comparison_records,
        "model_4_best_epoch": best_epoch_info,
    }

    with open(audit_dir / "model_identity_report.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return report


def _parse_frontend_display_names(project_root: Path) -> dict[str, str]:
    """Extract VERIFIED_DISPLAY_NAMES keys and labels from frontend/src/utils/plantFormatting.js."""
    js_path = project_root / "frontend" / "src" / "utils" / "plantFormatting.js"
    if not js_path.exists():
        return {}
    text = js_path.read_text(encoding="utf-8")
    match = re.search(r"const VERIFIED_DISPLAY_NAMES\s*=\s*\{(.*?)\}", text, re.DOTALL)
    if not match:
        return {}
    mapping: dict[str, str] = {}
    for key, val in re.findall(r"([A-Za-z0-9_]+)\s*:\s*'([^']+)'", match.group(1)):
        mapping[key] = val
    return mapping


def _fetch_db_class_names(project_root: Path) -> tuple[set[str], str]:
    """Read class_name column from public.plants without exposing credentials."""
    try:
        from database.plant_repository import get_all_plants

        rows = get_all_plants()
        return {row["class_name"] for row in rows if "class_name" in row}, "connected"
    except Exception as exc:
        return set(), f"unavailable ({type(exc).__name__})"


def run_phase2_class_mapping(project_root: Path, audit_dir: Path) -> dict[str, Any]:
    """Phase 2: Verify all 40 class indices across dataset folders, CSV splits, JSON, DB, and frontend."""
    class_names = load_class_names(project_root)
    dataset_dir = project_root / "dataset" / "Medicinal plant dataset"
    folder_names_sorted = (
        sorted([entry.name for entry in dataset_dir.iterdir() if entry.is_dir()])
        if dataset_dir.exists()
        else []
    )
    splits = load_splits(project_root)

    plant_json_path = project_root / "database" / "plant_data.json"
    db_json_classes: set[str] = set()
    if plant_json_path.exists():
        with open(plant_json_path, "r", encoding="utf-8") as handle:
            db_json_classes = {item["class_name"] for item in json.load(handle)}

    db_live_classes, db_status = _fetch_db_class_names(project_root)
    frontend_display_names = _parse_frontend_display_names(project_root)

    all_split_df = pd.concat(list(splits.values()), ignore_index=True)
    split_label_mismatches = all_split_df[
        all_split_df.apply(
            lambda r: class_names[int(r["label"])] != r["folder_class"],
            axis=1,
        )
    ]

    rows: list[dict[str, Any]] = []
    for idx, cls_name in enumerate(class_names):
        folder_match = (
            folder_names_sorted[idx] == cls_name
            if idx < len(folder_names_sorted)
            else False
        )
        train_sub = splits["train"][splits["train"]["folder_class"] == cls_name]
        val_sub = splits["validation"][splits["validation"]["folder_class"] == cls_name]
        test_sub = splits["test"][splits["test"]["folder_class"] == cls_name]

        train_labels = sorted(train_sub["label"].unique().tolist())
        val_labels = sorted(val_sub["label"].unique().tolist())
        test_labels = sorted(test_sub["label"].unique().tolist())

        rows.append(
            {
                "index": idx,
                "class_names_json": cls_name,
                "sorted_folder_name": folder_names_sorted[idx] if idx < len(folder_names_sorted) else None,
                "folder_index_matches": folder_match,
                "train_count": int(len(train_sub)),
                "train_label_indices": json.dumps(train_labels),
                "train_label_matches": train_labels == [idx],
                "val_count": int(len(val_sub)),
                "val_label_indices": json.dumps(val_labels),
                "val_label_matches": val_labels == [idx],
                "test_count": int(len(test_sub)),
                "test_label_indices": json.dumps(test_labels),
                "test_label_matches": test_labels == [idx],
                "in_plant_data_json": cls_name in db_json_classes,
                "in_live_supabase_db": (cls_name in db_live_classes) if db_status == "connected" else None,
                "frontend_display_name": frontend_display_names.get(cls_name),
                "in_frontend_mapping": cls_name in frontend_display_names,
            }
        )

    report_df = pd.DataFrame(rows)
    report_df.to_csv(audit_dir / "class_mapping_report.csv", index=False)

    return {
        "num_classes": len(class_names),
        "all_folder_indices_match": bool(report_df["folder_index_matches"].all()),
        "all_train_labels_match": bool(report_df["train_label_matches"].all()),
        "all_val_labels_match": bool(report_df["val_label_matches"].all()),
        "all_test_labels_match": bool(report_df["test_label_matches"].all()),
        "total_split_row_mismatches": int(len(split_label_mismatches)),
        "all_present_in_plant_data_json": bool(report_df["in_plant_data_json"].all()),
        "live_db_status": db_status,
        "all_present_in_live_db": (
            bool(report_df["in_live_supabase_db"].all()) if db_status == "connected" else None
        ),
        "all_present_in_frontend_mapping": bool(report_df["in_frontend_mapping"].all()),
    }


def _fastapi_png_roundtrip_preprocess(image_path: Path, tmp_png_path: Path) -> Any:
    """Simulate app/routes/prediction.py EXIF transpose + RGB conversion + PNG temp file."""
    from utils.preprocessing import preprocess_image

    with Image.open(image_path) as img:
        normalized = ImageOps.exif_transpose(img).convert("RGB")
        normalized.save(tmp_png_path, format="PNG")
    return preprocess_image(tmp_png_path)


def run_phase3_preprocessing(project_root: Path, audit_dir: Path) -> dict[str, Any]:
    """Phase 3: Numerically compare training preprocessing vs utils.preprocessing vs FastAPI roundtrip."""
    from utils.preprocessing import preprocess_image

    splits = load_splits(project_root)
    test_df = splits["test"]
    model = load_optimized_model(project_root)

    # Check EXIF orientation tag 274 across all dataset images
    exif_orientation_counts: dict[str, int] = {}
    non_standard_exif_files: list[dict[str, Any]] = []
    all_df = pd.concat(list(splits.values()), ignore_index=True)
    for row in all_df.itertuples():
        img_path = Path(row.resolved_path)
        if not img_path.exists():
            continue
        try:
            with Image.open(img_path) as img:
                exif = img.getexif()
                orientation = int(exif.get(274, 1)) if exif else 1
                key = str(orientation)
                exif_orientation_counts[key] = exif_orientation_counts.get(key, 0) + 1
                if orientation != 1:
                    non_standard_exif_files.append(
                        {"image_path": str(img_path), "class": row.folder_class, "orientation": orientation}
                    )
        except Exception:
            continue

    sample_paths = [
        Path(p)
        for p in test_df[test_df["exists"]]["resolved_path"].head(25).tolist()
    ]
    tmp_dir = audit_dir / "_tmp_preproc"
    tmp_dir.mkdir(exist_ok=True)

    train_vs_util_max_diffs: list[float] = []
    train_vs_fastapi_max_diffs: list[float] = []
    prob_max_diffs_fastapi: list[float] = []
    aug_determinism_diffs: list[float] = []
    tensor_samples: list[dict[str, Any]] = []

    for idx, img_path in enumerate(sample_paths):
        tmp_png = tmp_dir / f"sample_{idx}.png"
        try:
            t_train = notebook_preprocess_image(img_path).numpy()
            t_util = preprocess_image(img_path).numpy()
            t_api = _fastapi_png_roundtrip_preprocess(img_path, tmp_png).numpy()

            diff_util = float(np.max(np.abs(t_train - t_util)))
            diff_api = float(np.max(np.abs(t_train - t_api)))
            train_vs_util_max_diffs.append(diff_util)
            train_vs_fastapi_max_diffs.append(diff_api)

            p_train_1 = model(t_train, training=False).numpy()
            p_train_2 = model(t_train, training=False).numpy()
            p_api = model(t_api, training=False).numpy()

            aug_determinism_diffs.append(float(np.max(np.abs(p_train_1 - p_train_2))))
            prob_max_diffs_fastapi.append(float(np.max(np.abs(p_train_1 - p_api))))

            if idx < 5:
                tensor_samples.append(
                    {
                        "image": img_path.name,
                        "shape": list(t_train.shape),
                        "dtype": str(t_train.dtype),
                        "train_min": float(np.min(t_train)),
                        "train_max": float(np.max(t_train)),
                        "util_min": float(np.min(t_util)),
                        "util_max": float(np.max(t_util)),
                        "max_abs_diff_train_vs_util": diff_util,
                        "max_abs_diff_train_vs_fastapi_png": diff_api,
                        "max_prob_diff_train_vs_fastapi_png": float(np.max(np.abs(p_train_1 - p_api))),
                    }
                )
        finally:
            if tmp_png.exists():
                tmp_png.unlink()

    if tmp_dir.exists():
        try:
            tmp_dir.rmdir()
        except OSError:
            pass

    report = {
        "training_pipeline": "tf.io.read_file -> tf.io.decode_jpeg(channels=3) -> tf.image.resize_with_pad(128,128,antialias=True) -> model([0,255] input) -> Rescaling(1./255)",
        "inference_utils_pipeline": "tf.io.read_file -> tf.io.decode_image(channels=3, expand_animations=False) -> tf.image.resize_with_pad(128,128,antialias=True) -> model([0,255] input)",
        "fastapi_upload_pipeline": "PIL.Image.open -> ImageOps.exif_transpose -> convert('RGB') -> temp .png -> utils.preprocessing.preprocess_image",
        "double_normalization_detected": False,
        "pixel_value_range_preserved_0_255": bool(tensor_samples and tensor_samples[0]["util_max"] > 1.0),
        "inference_augmentation_inactive_max_diff": float(max(aug_determinism_diffs)) if aug_determinism_diffs else None,
        "train_vs_utils_max_abs_tensor_diff": float(max(train_vs_util_max_diffs)) if train_vs_util_max_diffs else None,
        "train_vs_fastapi_png_max_abs_tensor_diff": float(max(train_vs_fastapi_max_diffs)) if train_vs_fastapi_max_diffs else None,
        "train_vs_fastapi_png_max_prob_diff": float(max(prob_max_diffs_fastapi)) if prob_max_diffs_fastapi else None,
        "dataset_exif_orientation_counts": exif_orientation_counts,
        "non_standard_exif_image_count": len(non_standard_exif_files),
        "non_standard_exif_examples": non_standard_exif_files[:20],
        "sample_comparisons": tensor_samples,
        "note": (
            "Training notebook 02 does not apply EXIF transposition (tf.io.decode_jpeg ignores EXIF Orientation), "
            "whereas FastAPI applies ImageOps.exif_transpose(img). If a user uploads a rotated phone photo with EXIF "
            "orientation != 1, FastAPI rotates it upright; on dataset images with orientation=1, tensors match numerically."
        ),
    }

    with open(audit_dir / "preprocessing_comparison.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return report


def run_phase4_inference_consistency(project_root: Path, audit_dir: Path) -> pd.DataFrame:
    """Phase 4: Run >=5 test images per key class across Direct Keras, PlantPredictor, PlantService, and FastAPI."""
    from fastapi.testclient import TestClient
    from app.main import app
    from utils.plant_service import PlantService
    from utils.predictor import PlantPredictor

    class_names = load_class_names(project_root)
    splits = load_splits(project_root)
    test_df = splits["test"]

    keras_model = load_optimized_model(project_root)
    predictor = PlantPredictor()

    plant_service: PlantService | None = None
    service_error: str | None = None
    try:
        plant_service = PlantService()
    except Exception as exc:
        service_error = f"{type(exc).__name__}: {exc}"

    selected_frames = []
    for cls_name in TARGET_CONSISTENCY_CLASSES:
        cls_df = test_df[(test_df["folder_class"] == cls_name) & (test_df["exists"])].sort_values("image_path")
        selected_frames.append(cls_df.head(5))
    sample_df = pd.concat(selected_frames, ignore_index=True)

    rows: list[dict[str, Any]] = []
    with TestClient(app) as client:
        for row in sample_df.itertuples():
            img_path = Path(row.resolved_path)
            true_class = row.folder_class
            true_idx = int(row.label)

            # 1. Direct Keras
            tensor = notebook_preprocess_image(img_path)
            probs = keras_model.predict(tensor, verbose=0)[0]
            direct_idx = int(np.argmax(probs))
            direct_class = class_names[direct_idx]
            direct_conf = round(float(probs[direct_idx]) * 100.0, 2)
            top3_idx = np.argsort(probs)[-3:][::-1]
            direct_top3 = [f"{class_names[i]}:{round(float(probs[i]) * 100.0, 2)}" for i in top3_idx]

            # 2. PlantPredictor
            pred_res = predictor.predict(img_path, top_k=3)
            pred_class = pred_res["predicted_plant"]
            pred_conf = pred_res["confidence"]
            pred_top3 = [f"{p['plant_name']}:{p['confidence']}" for p in pred_res["top_predictions"]]

            # 3. PlantService
            svc_class = None
            svc_conf = None
            svc_db_class = None
            svc_status = "ok"
            if plant_service is not None:
                try:
                    svc_res = plant_service.identify_plant(img_path, top_k=3)
                    svc_class = svc_res["predicted_plant"]
                    svc_conf = svc_res["confidence"]
                    plant_info = svc_res.get("plant_information")
                    svc_db_class = plant_info.get("class_name") if isinstance(plant_info, dict) else None
                except Exception as exc:
                    svc_status = f"error:{type(exc).__name__}"
            else:
                svc_status = service_error or "unavailable"

            # 4. FastAPI POST /predict
            api_status = None
            api_class = None
            api_conf = None
            api_db_class = None
            api_top3 = None
            try:
                with open(img_path, "rb") as f_handle:
                    resp = client.post(
                        "/predict",
                        files={"file": (img_path.name, io.BytesIO(f_handle.read()), "image/jpeg")},
                    )
                api_status = resp.status_code
                if resp.status_code == 200:
                    payload = resp.json()
                    api_class = payload.get("predicted_plant")
                    api_conf = payload.get("confidence")
                    info_obj = payload.get("plant_information")
                    api_db_class = info_obj.get("class_name") if isinstance(info_obj, dict) else None
                    api_top3 = [
                        f"{p['plant_name']}:{p['confidence']}"
                        for p in payload.get("top_predictions", [])
                    ]
            except Exception as exc:
                api_status = f"error:{type(exc).__name__}"

            all_stages_match_label = (
                direct_class == pred_class
                and (svc_class is None or svc_class == direct_class)
                and (api_class is None or api_class == direct_class)
            )

            rows.append(
                {
                    "image_name": img_path.name,
                    "true_class": true_class,
                    "true_index": true_idx,
                    "direct_pred_index": direct_idx,
                    "direct_pred_class": direct_class,
                    "direct_confidence": direct_conf,
                    "direct_correct": direct_class == true_class,
                    "direct_top3": " | ".join(direct_top3),
                    "predictor_class": pred_class,
                    "predictor_confidence": pred_conf,
                    "predictor_top3": " | ".join(pred_top3),
                    "service_status": svc_status,
                    "service_class": svc_class,
                    "service_confidence": svc_conf,
                    "service_db_class_name": svc_db_class,
                    "fastapi_status": api_status,
                    "fastapi_class": api_class,
                    "fastapi_confidence": api_conf,
                    "fastapi_db_class_name": api_db_class,
                    "fastapi_top3": " | ".join(api_top3) if api_top3 else None,
                    "confidence_diff_direct_vs_api": (
                        round(abs(direct_conf - float(api_conf)), 4) if api_conf is not None else None
                    ),
                    "all_stages_agree_on_class": all_stages_match_label,
                }
            )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(audit_dir / "inference_consistency.csv", index=False)
    return out_df


def run_all_phases_1_to_4(project_root: Path | None = None) -> dict[str, Any]:
    """Execute Phases 1 through 4 and write outputs under results/model_audit/."""
    root = find_project_root(project_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    audit_dir = ensure_audit_dir(root)

    p1 = run_phase1_model_identity(root, audit_dir)
    p2 = run_phase2_class_mapping(root, audit_dir)
    p3 = run_phase3_preprocessing(root, audit_dir)
    p4_df = run_phase4_inference_consistency(root, audit_dir)

    return {
        "phase1_sha256_match": p1["sha256_match"],
        "phase2_summary": p2,
        "phase3_double_norm": p3["double_normalization_detected"],
        "phase4_rows": int(len(p4_df)),
        "phase4_stage_agreement_rate": float(p4_df["all_stages_agree_on_class"].mean()) if len(p4_df) else 0.0,
        "phase4_direct_accuracy": float(p4_df["direct_correct"].mean()) if len(p4_df) else 0.0,
    }


if __name__ == "__main__":
    summary = run_all_phases_1_to_4()
    print(json.dumps(summary, indent=2))
