"""Phase 5 Diagnostic Audit: Full held-out test-set evaluation (892 images)."""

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
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    top_k_accuracy_score,
)

from audit.common import (
    ensure_audit_dir,
    find_project_root,
    load_class_names,
    load_optimized_model,
    load_splits,
    notebook_preprocess_image,
)


def _confidence_summary(values: np.ndarray) -> dict[str, Any]:
    """Summarize softmax confidence percentages [0, 100] for a subset."""
    if values.size == 0:
        return {"count": 0}
    return {
        "count": int(values.size),
        "mean": round(float(np.mean(values)), 4),
        "std": round(float(np.std(values)), 4),
        "min": round(float(np.min(values)), 4),
        "p25": round(float(np.percentile(values, 25)), 4),
        "median": round(float(np.median(values)), 4),
        "p75": round(float(np.percentile(values, 75)), 4),
        "max": round(float(np.max(values)), 4),
        "pct_ge_80": round(float(np.mean(values >= 80.0) * 100.0), 2),
        "pct_50_to_80": round(float(np.mean((values >= 50.0) & (values < 80.0)) * 100.0), 2),
        "pct_lt_50": round(float(np.mean(values < 50.0) * 100.0), 2),
    }


def predict_split_probabilities(
    model: Any,
    df: pd.DataFrame,
    batch_size: int = 32,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Run batch inference using exact notebook resize_with_pad preprocessing."""
    import tensorflow as tf

    valid_df = df[df["exists"]].reset_index(drop=True)
    paths = valid_df["resolved_path"].tolist()
    labels = valid_df["label"].to_numpy(dtype=np.int64)

    tensors = [notebook_preprocess_image(p)[0] for p in paths]
    if not tensors:
        return np.empty((0, 40), dtype=np.float32), labels, paths

    batch_tensor = tf.stack(tensors, axis=0)
    probs = model.predict(batch_tensor, batch_size=batch_size, verbose=0)
    return np.asarray(probs, dtype=np.float64), labels, paths


def _save_confusion_matrix_plot(
    cm: np.ndarray,
    class_names: list[str],
    output_path: Path,
) -> None:
    """Save a readable 40-class confusion matrix figure."""
    fig, ax = plt.subplots(figsize=(18, 16))
    im = ax.imshow(cm, interpolation="nearest", cmap="Greens")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ticks = np.arange(len(class_names))
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels(class_names, rotation=90, fontsize=8)
    ax.set_yticklabels(class_names, fontsize=8)
    ax.set_xlabel("Predicted Class", fontsize=11, fontweight="bold")
    ax.set_ylabel("True Class", fontsize=11, fontweight="bold")
    ax.set_title("Optimized CNN - Held-Out Test Set Confusion Matrix (n=892)", fontsize=14, fontweight="bold")

    threshold = cm.max() / 2.0 if cm.max() > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = int(cm[i, j])
            if val > 0:
                ax.text(
                    j,
                    i,
                    str(val),
                    ha="center",
                    va="center",
                    fontsize=7,
                    color="white" if val > threshold else "#111827",
                )

    plt.tight_layout()
    fig.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def run_phase5_test_evaluation(project_root: Path | None = None) -> dict[str, Any]:
    """Evaluate best_cnn_optimized.keras on all 892 held-out test images."""
    root = find_project_root(project_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    audit_dir = ensure_audit_dir(root)

    class_names = load_class_names(root)
    test_df = load_splits(root)["test"]
    missing_count = int((~test_df["exists"]).sum())

    model = load_optimized_model(root)
    probs, y_true, resolved_paths = predict_split_probabilities(model, test_df)
    y_pred = np.argmax(probs, axis=1)
    max_conf_pct = np.max(probs, axis=1) * 100.0
    correct_mask = y_pred == y_true

    all_labels = list(range(len(class_names)))
    test_acc = float(accuracy_score(y_true, y_pred))
    balanced_acc = float(balanced_accuracy_score(y_true, y_pred))
    test_loss_val = float(log_loss(y_true, np.clip(probs, 1e-7, 1.0 - 1e-7), labels=all_labels))
    top3_acc = float(top_k_accuracy_score(y_true, probs, k=3, labels=all_labels))
    macro_p = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    macro_r = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    report_dict = classification_report(
        y_true,
        y_pred,
        labels=all_labels,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    report_rows = []
    for cls_name in class_names:
        m = report_dict[cls_name]
        report_rows.append(
            {
                "class_name": cls_name,
                "precision": round(float(m["precision"]), 6),
                "recall": round(float(m["recall"]), 6),
                "f1_score": round(float(m["f1-score"]), 6),
                "support": int(m["support"]),
            }
        )
    report_df = pd.DataFrame(report_rows)
    report_df.to_csv(audit_dir / "classification_report.csv", index=False)

    cm = confusion_matrix(y_true, y_pred, labels=all_labels)
    _save_confusion_matrix_plot(cm, class_names, audit_dir / "confusion_matrix.png")

    confused_pairs: list[dict[str, Any]] = []
    for i in range(len(class_names)):
        for j in range(len(class_names)):
            if i != j and cm[i, j] > 0:
                confused_pairs.append(
                    {
                        "true_class": class_names[i],
                        "predicted_class": class_names[j],
                        "count": int(cm[i, j]),
                    }
                )
    confused_pairs.sort(key=lambda x: (-x["count"], x["true_class"], x["predicted_class"]))

    # Save row-level misclassification analysis (all misclassified rows + summary columns)
    misclassified_rows: list[dict[str, Any]] = []
    for idx in range(len(y_true)):
        if not correct_mask[idx]:
            p_vec = probs[idx]
            top3 = np.argsort(p_vec)[-3:][::-1]
            misclassified_rows.append(
                {
                    "image_path": resolved_paths[idx],
                    "image_name": Path(resolved_paths[idx]).name,
                    "true_class": class_names[int(y_true[idx])],
                    "predicted_class": class_names[int(y_pred[idx])],
                    "predicted_confidence_pct": round(float(max_conf_pct[idx]), 2),
                    "true_class_prob_pct": round(float(p_vec[int(y_true[idx])] * 100.0), 2),
                    "top3_predictions": " | ".join(
                        f"{class_names[k]}:{round(float(p_vec[k] * 100.0), 2)}" for k in top3
                    ),
                }
            )
    misclassified_df = pd.DataFrame(misclassified_rows).sort_values(
        by="predicted_confidence_pct", ascending=False
    ) if misclassified_rows else pd.DataFrame(
        columns=[
            "image_path",
            "image_name",
            "true_class",
            "predicted_class",
            "predicted_confidence_pct",
            "true_class_prob_pct",
            "top3_predictions",
        ]
    )
    misclassified_df.to_csv(audit_dir / "misclassification_analysis.csv", index=False)

    # Also store per-prediction cache inside model_audit for calibration reuse
    pred_cache_df = pd.DataFrame(
        {
            "image_path": resolved_paths,
            "true_label": y_true,
            "pred_label": y_pred,
            "correct": correct_mask,
            "max_prob": np.max(probs, axis=1),
        }
    )
    pred_cache_df.to_csv(audit_dir / "_test_predictions_cache.csv", index=False)

    metrics_payload = {
        "test_total_rows": int(len(test_df)),
        "test_evaluated_images": int(len(y_true)),
        "missing_test_images": missing_count,
        "correct_predictions": int(np.sum(correct_mask)),
        "incorrect_predictions": int(np.sum(~correct_mask)),
        "test_accuracy": round(test_acc, 6),
        "test_accuracy_pct": round(test_acc * 100.0, 4),
        "test_loss": round(test_loss_val, 6),
        "balanced_accuracy": round(balanced_acc, 6),
        "balanced_accuracy_pct": round(balanced_acc * 100.0, 4),
        "macro_precision": round(macro_p, 6),
        "macro_recall": round(macro_r, 6),
        "macro_f1": round(macro_f1, 6),
        "weighted_f1": round(weighted_f1, 6),
        "top_3_accuracy": round(top3_acc, 6),
        "top_3_accuracy_pct": round(top3_acc * 100.0, 4),
        "confidence_correct_distribution": _confidence_summary(max_conf_pct[correct_mask]),
        "confidence_incorrect_distribution": _confidence_summary(max_conf_pct[~correct_mask]),
        "most_confused_pairs_top15": confused_pairs[:15],
        "lowest_f1_classes_top10": report_df.sort_values("f1_score", ascending=True)
        .head(10)
        .to_dict(orient="records"),
    }

    with open(audit_dir / "test_metrics.json", "w", encoding="utf-8") as handle:
        json.dump(metrics_payload, handle, indent=2)
    return metrics_payload


if __name__ == "__main__":
    print(json.dumps(run_phase5_test_evaluation(), indent=2))
