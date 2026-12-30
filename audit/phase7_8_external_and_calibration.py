"""Phase 7 & Phase 8 Diagnostic Audit: External evaluation and confidence reliability / calibration."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

from audit.common import (
    ensure_audit_dir,
    find_project_root,
    load_class_names,
    load_optimized_model,
    load_splits,
)
from audit.phase5_test_eval import predict_split_probabilities


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _collect_external_images(folder: Path, dataset_group: str) -> list[dict[str, Any]]:
    """Collect image files under an external evaluation directory."""
    if not folder.exists():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            rel = path.relative_to(folder)
            ground_truth_label = rel.parts[0] if len(rel.parts) > 1 else "unspecified"
            items.append(
                {
                    "dataset_group": dataset_group,
                    "ground_truth_label": ground_truth_label,
                    "image_path": str(path),
                    "image_name": path.name,
                }
            )
    return items


def run_phase7_external_evaluation(project_root: Path | None = None) -> dict[str, Any]:
    """Evaluate verified external, non-plant, and unsupported-plant photographs if available."""
    root = find_project_root(project_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    audit_dir = ensure_audit_dir(root)

    from utils.predictor import PlantPredictor

    folders = {
        "supported_external": root / "dataset" / "external_test_dataset",
        "non_plant_ood": root / "dataset" / "non_plant_test_dataset",
        "unsupported_plant_ood": root / "dataset" / "unsupported_plant_test_dataset",
    }

    collected: list[dict[str, Any]] = []
    folder_counts: dict[str, int] = {}
    for group_name, folder in folders.items():
        items = _collect_external_images(folder, group_name)
        folder_counts[group_name] = len(items)
        collected.extend(items)

    if not collected:
        status = {
            "status": "no_external_images_available",
            "message": (
                "No external, non-plant, or unsupported-plant test images were found in the evaluation directories. "
                "Evaluation pipeline is ready; no fabricated external metrics were generated."
            ),
            "folder_counts": folder_counts,
            "folders": {k: str(v) for k, v in folders.items()},
        }
        with open(audit_dir / "external_evaluation_status.json", "w", encoding="utf-8") as handle:
            json.dump(status, handle, indent=2)
        return status

    predictor = PlantPredictor()
    rows: list[dict[str, Any]] = []
    for item in collected:
        try:
            pred = predictor.predict(item["image_path"], top_k=3)
            top3 = " | ".join(f"{x['plant_name']}:{x['confidence']}" for x in pred["top_predictions"])
            is_supported = item["dataset_group"] == "supported_external"
            rows.append(
                {
                    "dataset_group": item["dataset_group"],
                    "ground_truth_label": item["ground_truth_label"],
                    "image_name": item["image_name"],
                    "image_path": item["image_path"],
                    "predicted_plant": pred["predicted_plant"],
                    "confidence_pct": pred["confidence"],
                    "top3_predictions": top3,
                    "is_correct_supported": (
                        pred["predicted_plant"] == item["ground_truth_label"] if is_supported else None
                    ),
                    "ood_overconfident_ge_50": (not is_supported) and (pred["confidence"] >= 50.0),
                    "ood_overconfident_ge_80": (not is_supported) and (pred["confidence"] >= 80.0),
                    "error": None,
                }
            )
        except Exception as exc:
            rows.append(
                {
                    **item,
                    "predicted_plant": None,
                    "confidence_pct": None,
                    "top3_predictions": None,
                    "is_correct_supported": None,
                    "ood_overconfident_ge_50": None,
                    "ood_overconfident_ge_80": None,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )

    ext_df = pd.DataFrame(rows)
    ext_df.to_csv(audit_dir / "external_evaluation.csv", index=False)

    supported_sub = ext_df[(ext_df["dataset_group"] == "supported_external") & (ext_df["error"].isna())]
    ood_sub = ext_df[(ext_df["dataset_group"] != "supported_external") & (ext_df["error"].isna())]

    status = {
        "status": "completed",
        "folder_counts": folder_counts,
        "total_evaluated": int(len(ext_df)),
        "supported_external_accuracy_pct": (
            round(float(supported_sub["is_correct_supported"].astype(float).mean() * 100.0), 2)
            if len(supported_sub)
            else None
        ),
        "ood_mean_confidence_pct": (
            round(float(ood_sub["confidence_pct"].mean()), 2) if len(ood_sub) else None
        ),
        "ood_ge_50_pct": (
            round(float(ood_sub["ood_overconfident_ge_50"].astype(float).mean() * 100.0), 2)
            if len(ood_sub)
            else None
        ),
        "ood_ge_80_pct": (
            round(float(ood_sub["ood_overconfident_ge_80"].astype(float).mean() * 100.0), 2)
            if len(ood_sub)
            else None
        ),
    }
    with open(audit_dir / "external_evaluation_status.json", "w", encoding="utf-8") as handle:
        json.dump(status, handle, indent=2)
    return status


def _compute_calibration_metrics(
    probs: np.ndarray,
    y_true: np.ndarray,
    num_classes: int,
    n_bins: int = 10,
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Compute ECE, Brier score, NLL, and reliability bins for multiclass predictions."""
    y_pred = np.argmax(probs, axis=1)
    confidences = np.max(probs, axis=1)
    accuracies = (y_pred == y_true).astype(np.float64)

    one_hot = np.eye(num_classes, dtype=np.float64)[y_true]
    brier = float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))
    nll = float(log_loss(y_true, np.clip(probs, 1e-7, 1.0 - 1e-7), labels=list(range(num_classes))))

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    mce = 0.0
    bin_rows: list[dict[str, Any]] = []
    n_total = len(y_true)

    for idx in range(n_bins):
        low, high = float(bin_edges[idx]), float(bin_edges[idx + 1])
        if idx == 0:
            mask = (confidences >= low) & (confidences <= high)
        else:
            mask = (confidences > low) & (confidences <= high)

        count = int(np.sum(mask))
        if count > 0:
            mean_conf = float(np.mean(confidences[mask]))
            emp_acc = float(np.mean(accuracies[mask]))
            gap = abs(emp_acc - mean_conf)
            ece += (count / n_total) * gap
            mce = max(mce, gap)
        else:
            mean_conf = np.nan
            emp_acc = np.nan
            gap = np.nan

        bin_rows.append(
            {
                "bin_low": round(low, 2),
                "bin_high": round(high, 2),
                "count": count,
                "mean_confidence": round(mean_conf, 6) if not np.isnan(mean_conf) else None,
                "empirical_accuracy": round(emp_acc, 6) if not np.isnan(emp_acc) else None,
                "abs_calibration_gap": round(gap, 6) if not np.isnan(gap) else None,
            }
        )

    metrics = {
        "n_samples": int(n_total),
        "accuracy": round(float(np.mean(accuracies)), 6),
        "mean_max_softmax": round(float(np.mean(confidences)), 6),
        "ece_10_bins": round(float(ece), 6),
        "mce_10_bins": round(float(mce), 6),
        "multiclass_brier_score": round(brier, 6),
        "nll_log_loss": round(nll, 6),
    }
    return metrics, pd.DataFrame(bin_rows)


def _compute_risk_coverage(probs: np.ndarray, y_true: np.ndarray, split_name: str) -> pd.DataFrame:
    """Compute risk (error rate on accepted) vs coverage across confidence thresholds."""
    y_pred = np.argmax(probs, axis=1)
    confidences = np.max(probs, axis=1)
    correct = (y_pred == y_true).astype(np.float64)

    thresholds = [0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]
    rows: list[dict[str, Any]] = []
    total = len(y_true)
    for thr in thresholds:
        accepted = confidences >= thr
        n_acc = int(np.sum(accepted))
        coverage = n_acc / total if total else 0.0
        sel_acc = float(np.mean(correct[accepted])) if n_acc > 0 else None
        sel_risk = (1.0 - sel_acc) if sel_acc is not None else None
        rows.append(
            {
                "split": split_name,
                "record_type": "risk_coverage",
                "threshold": thr,
                "accepted_count": n_acc,
                "coverage": round(coverage, 6),
                "selective_accuracy": round(sel_acc, 6) if sel_acc is not None else None,
                "selective_risk": round(sel_risk, 6) if sel_risk is not None else None,
            }
        )
    return pd.DataFrame(rows)


def _save_calibration_plots(
    val_bins: pd.DataFrame,
    test_bins: pd.DataFrame,
    val_rc: pd.DataFrame,
    test_rc: pd.DataFrame,
    audit_dir: Path,
) -> None:
    """Save reliability diagram and risk-coverage curve figures."""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")

    v_clean = val_bins.dropna(subset=["mean_confidence", "empirical_accuracy"])
    t_clean = test_bins.dropna(subset=["mean_confidence", "empirical_accuracy"])
    ax.plot(
        v_clean["mean_confidence"],
        v_clean["empirical_accuracy"],
        marker="o",
        linewidth=2,
        label="Validation Split",
        color="#166534",
    )
    ax.plot(
        t_clean["mean_confidence"],
        t_clean["empirical_accuracy"],
        marker="s",
        linewidth=2,
        label="Test Split",
        color="#0284c7",
    )
    ax.set_xlabel("Mean Predicted Softmax Confidence")
    ax.set_ylabel("Empirical Accuracy")
    ax.set_title("Reliability Diagram - Optimized CNN (40 Classes)")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.25)
    ax.legend()
    plt.tight_layout()
    fig.savefig(audit_dir / "reliability_diagram.png", dpi=220)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 6))
    v_rc = val_rc.dropna(subset=["selective_risk"])
    t_rc = test_rc.dropna(subset=["selective_risk"])
    ax.plot(
        v_rc["coverage"],
        v_rc["selective_risk"],
        marker="o",
        linewidth=2,
        label="Validation Split",
        color="#166534",
    )
    ax.plot(
        t_rc["coverage"],
        t_rc["selective_risk"],
        marker="s",
        linewidth=2,
        label="Test Split",
        color="#dc2626",
    )
    ax.set_xlabel("Coverage (Fraction Above Confidence Threshold)")
    ax.set_ylabel("Selective Risk (Error Rate on Accepted Samples)")
    ax.set_title("Risk vs. Coverage Curve Across Confidence Thresholds")
    ax.set_xlim(0, 1.05)
    ax.set_ylim(0, max(0.25, float(max(v_rc["selective_risk"].max(), t_rc["selective_risk"].max())) * 1.15))
    ax.grid(alpha=0.25)
    ax.legend()
    plt.tight_layout()
    fig.savefig(audit_dir / "risk_coverage_curve.png", dpi=220)
    plt.close(fig)


def run_phase8_confidence_analysis(project_root: Path | None = None) -> dict[str, Any]:
    """Phase 8: Measure confidence calibration and threshold behavior on validation and test splits."""
    root = find_project_root(project_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    audit_dir = ensure_audit_dir(root)

    class_names = load_class_names(root)
    num_classes = len(class_names)
    splits = load_splits(root)
    model = load_optimized_model(root)

    val_probs, val_y, _ = predict_split_probabilities(model, splits["validation"])
    test_probs, test_y, _ = predict_split_probabilities(model, splits["test"])

    val_metrics, val_bins = _compute_calibration_metrics(val_probs, val_y, num_classes)
    test_metrics, test_bins = _compute_calibration_metrics(test_probs, test_y, num_classes)

    val_bins.insert(0, "record_type", "reliability_bin")
    val_bins.insert(0, "split", "validation")
    test_bins.insert(0, "record_type", "reliability_bin")
    test_bins.insert(0, "split", "test")

    val_rc = _compute_risk_coverage(val_probs, val_y, "validation")
    test_rc = _compute_risk_coverage(test_probs, test_y, "test")

    combined_df = pd.concat([val_bins, test_bins, val_rc, test_rc], ignore_index=True)
    combined_df.to_csv(audit_dir / "confidence_analysis.csv", index=False)

    _save_calibration_plots(val_bins, test_bins, val_rc, test_rc, audit_dir)

    summary = {
        "validation_calibration": val_metrics,
        "test_calibration": test_metrics,
        "note": "Threshold analysis for provisional policy design must be chosen on validation split only, not tuned on test split.",
    }
    with open(audit_dir / "confidence_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return summary


if __name__ == "__main__":
    p7 = run_phase7_external_evaluation()
    p8 = run_phase8_confidence_analysis()
    print(json.dumps({"phase7": p7, "phase8": p8}, indent=2))
