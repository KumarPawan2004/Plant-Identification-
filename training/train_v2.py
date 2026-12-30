"""Train PlantID v2 (EfficientNetB0 @ 224x224) on clean group splits with Plant-Gate OOD detection & Temperature Scaling."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from audit.common import find_project_root, load_class_names
from audit.phase7_8_external_and_calibration import _compute_calibration_metrics
from training.build_clean_splits import build_clean_splits
from utils.preprocessing import IMG_SIZE_V2, load_exif_rgb_resized


SEED = 42
BATCH_SIZE = 32
STAGE1_EPOCHS = 15
STAGE2_EPOCHS = 25


def _decode_exif_tf(path_tensor: tf.Tensor, label_tensor: tf.Tensor | None = None):
    """Stream EXIF-transposed RGB 224x224 tensor without preloading entire dataset into RAM."""

    def _py_load(raw_path: bytes) -> np.ndarray:
        path_str = raw_path.decode("utf-8") if isinstance(raw_path, bytes) else str(raw_path)
        return load_exif_rgb_resized(path_str, img_size=IMG_SIZE_V2).numpy()

    img = tf.numpy_function(_py_load, [path_tensor], tf.float32)
    img.set_shape((IMG_SIZE_V2[0], IMG_SIZE_V2[1], 3))
    if label_tensor is None:
        return img
    return img, label_tensor


def _make_dataset(
    paths: list[str],
    labels: np.ndarray,
    num_classes: int,
    training: bool = False,
) -> tf.data.Dataset:
    one_hot = tf.one_hot(labels, depth=num_classes, dtype=tf.float32)
    ds = tf.data.Dataset.from_tensor_slices((paths, one_hot))
    if training:
        ds = ds.shuffle(buffer_size=len(paths), seed=SEED, reshuffle_each_iteration=True)
    ds = ds.map(_decode_exif_tf, num_parallel_calls=tf.data.AUTOTUNE)
    return ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)


def _build_models(num_classes: int) -> tuple[keras.Model, keras.Model, keras.Model, keras.Model]:
    """Build frozen ImageNet gate, augmentation trainer, and inference core model."""
    base_model = keras.applications.EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=(IMG_SIZE_V2[0], IMG_SIZE_V2[1], 3),
        pooling="avg",
    )
    base_model.trainable = False

    # Independent frozen ImageNet backbone for Plant-vs-Non-Plant Gate
    imagenet_gate = keras.applications.EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=(IMG_SIZE_V2[0], IMG_SIZE_V2[1], 3),
        pooling="avg",
    )
    imagenet_gate.trainable = False

    core_in = keras.Input(shape=(IMG_SIZE_V2[0], IMG_SIZE_V2[1], 3), name="image_input")
    feats = base_model(core_in)
    x = layers.Dropout(0.35, name="head_dropout_1")(feats)
    emb = layers.Dense(256, activation="relu", name="embedding_256")(x)
    x = layers.Dropout(0.30, name="head_dropout_2")(emb)
    logits = layers.Dense(num_classes, name="logits_40")(x)
    probs = layers.Activation("softmax", dtype="float32", name="probs_40")(logits)

    core_classifier = keras.Model(
        inputs=core_in,
        outputs={"probs": probs, "logits": logits, "embedding": emb},
        name="PlantID_EfficientNetB0_Core",
    )

    aug_layer = keras.Sequential(
        [
            layers.RandomFlip("horizontal_and_vertical"),
            layers.RandomRotation(0.15),
            layers.RandomZoom(0.15),
            layers.RandomTranslation(0.10, 0.10),
            layers.RandomBrightness(0.15),
            layers.RandomContrast(0.15),
        ],
        name="real_world_augmentation",
    )

    train_in = keras.Input(shape=(IMG_SIZE_V2[0], IMG_SIZE_V2[1], 3), name="train_image_input")
    train_out = core_classifier(aug_layer(train_in))["probs"]
    train_model = keras.Model(inputs=train_in, outputs=train_out, name="PlantID_v2_Trainer")

    return train_model, core_classifier, base_model, imagenet_gate


def _l2_normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=-1, keepdims=True)
    return mat / np.maximum(norms, 1e-8)


def _softmax_np(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    scaled = logits / max(float(temperature), 1e-4)
    shifted = scaled - np.max(scaled, axis=-1, keepdims=True)
    exp_v = np.exp(shifted)
    return exp_v / np.sum(exp_v, axis=-1, keepdims=True)


def _fit_temperature_scaling(val_logits: np.ndarray, val_labels: np.ndarray) -> float:
    """Minimize validation NLL wrt scalar temperature T using golden-section search."""
    n = len(val_labels)

    def nll_for_t(temp: float) -> float:
        probs = np.clip(_softmax_np(val_logits, temp), 1e-7, 1.0 - 1e-7)
        return float(-np.mean(np.log(probs[np.arange(n), val_labels])))

    low, high = 0.25, 5.0
    phi = (np.sqrt(5.0) - 1.0) / 2.0
    c = high - phi * (high - low)
    d = low + phi * (high - low)
    fc, fd = nll_for_t(c), nll_for_t(d)

    for _ in range(40):
        if fc < fd:
            high, d, fd = d, c, fc
            c = high - phi * (high - low)
            fc = nll_for_t(c)
        else:
            low, c, fc = c, d, fd
            d = low + phi * (high - low)
            fd = nll_for_t(d)

    return round(float((low + high) / 2.0), 6)


def _fit_ood_and_calibration(
    core_classifier: keras.Model,
    imagenet_gate: keras.Model,
    train_eval_ds: tf.data.Dataset,
    train_y: np.ndarray,
    val_ds: tf.data.Dataset,
    val_y: np.ndarray,
    num_classes: int,
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    """Fit Plant-Gate stats, fine-tuned class centroids, and Temperature Scaling using train+val ONLY."""
    # 1. Frozen ImageNet 1280-D Plant Gate stats (from train_split_clean)
    train_gate_feats = _l2_normalize(imagenet_gate.predict(train_eval_ds, verbose=0))
    val_gate_feats = _l2_normalize(imagenet_gate.predict(val_ds, verbose=0))

    gate_global_centroid = _l2_normalize(np.mean(train_gate_feats, axis=0, keepdims=True))[0]
    gate_class_centroids = np.zeros((num_classes, train_gate_feats.shape[1]), dtype=np.float32)
    for c in range(num_classes):
        mask = train_y == c
        gate_class_centroids[c] = _l2_normalize(np.mean(train_gate_feats[mask], axis=0, keepdims=True))[0]

    # Regularized inverse covariance (shrinkage = 0.1) for Mahalanobis scoring
    centered = train_gate_feats - gate_global_centroid
    cov = np.cov(centered, rowvar=False) + 0.10 * np.eye(centered.shape[1], dtype=np.float64)
    gate_precision = np.linalg.inv(cov).astype(np.float32)

    val_gate_max_cos = np.max(val_gate_feats @ gate_class_centroids.T, axis=1)
    val_gate_diff = val_gate_feats - gate_global_centroid
    val_gate_mahal = np.sqrt(np.maximum(np.sum((val_gate_diff @ gate_precision) * val_gate_diff, axis=1), 0.0))

    # Conservative validation quantiles (~99% plant recall, widened slightly for wild background variance)
    gate_min_cos = float(np.percentile(val_gate_max_cos, 1.0) * 0.85)
    gate_max_mahal = float(np.percentile(val_gate_mahal, 99.0) * 1.25)

    # 2. Fine-tuned Classifier OOD + Temperature Scaling (strictly on validation_split_clean)
    train_out = core_classifier.predict(train_eval_ds, verbose=0)
    val_out = core_classifier.predict(val_ds, verbose=0)

    train_emb = _l2_normalize(train_out["embedding"])
    val_emb = _l2_normalize(val_out["embedding"])
    val_logits = val_out["logits"]

    ft_class_centroids = np.zeros((num_classes, train_emb.shape[1]), dtype=np.float32)
    for c in range(num_classes):
        mask = train_y == c
        ft_class_centroids[c] = _l2_normalize(np.mean(train_emb[mask], axis=0, keepdims=True))[0]

    temperature = _fit_temperature_scaling(val_logits, val_y)
    val_probs_cal = _softmax_np(val_logits, temperature)

    val_ft_max_cos = np.max(val_emb @ ft_class_centroids.T, axis=1)
    val_cal_max_conf = np.max(val_probs_cal, axis=1)
    val_entropy_norm = -np.sum(
        val_probs_cal * np.log(np.clip(val_probs_cal, 1e-9, 1.0)), axis=1
    ) / np.log(float(num_classes))

    ft_min_cos = float(np.percentile(val_ft_max_cos, 1.0) * 0.88)
    min_calibrated_confidence = 0.45
    max_normalized_entropy = 0.82

    val_cal_before, _ = _compute_calibration_metrics(val_out["probs"], val_y, num_classes)
    val_cal_after, _ = _compute_calibration_metrics(val_probs_cal, val_y, num_classes)

    config = {
        "model_version": "v2_efficientnetb0_calibrated",
        "backbone": "EfficientNetB0",
        "img_size": list(IMG_SIZE_V2),
        "temperature": temperature,
        "plant_gate": {
            "gate_min_class_cosine": round(gate_min_cos, 6),
            "gate_max_mahalanobis": round(gate_max_mahal, 6),
            "val_cos_p01": round(float(np.percentile(val_gate_max_cos, 1.0)), 6),
            "val_cos_median": round(float(np.median(val_gate_max_cos)), 6),
            "val_mahal_p99": round(float(np.percentile(val_gate_mahal, 99.0)), 6),
        },
        "species_ood": {
            "ft_min_class_cosine": round(ft_min_cos, 6),
            "min_calibrated_confidence": min_calibrated_confidence,
            "max_normalized_entropy": max_normalized_entropy,
            "val_ft_cos_p01": round(float(np.percentile(val_ft_max_cos, 1.0)), 6),
            "val_ft_cos_median": round(float(np.median(val_ft_max_cos)), 6),
            "val_cal_conf_p05": round(float(np.percentile(val_cal_max_conf, 5.0)), 6),
            "val_entropy_p95": round(float(np.percentile(val_entropy_norm, 95.0)), 6),
        },
        "validation_calibration_before_temp_scaling": val_cal_before,
        "validation_calibration_after_temp_scaling": val_cal_after,
    }
    stats_arrays = {
        "gate_global_centroid": gate_global_centroid.astype(np.float32),
        "gate_class_centroids": gate_class_centroids.astype(np.float32),
        "gate_precision": gate_precision.astype(np.float32),
        "ft_class_centroids": ft_class_centroids.astype(np.float32),
    }
    return config, stats_arrays


def train_and_evaluate_v2(project_root: Path | None = None) -> dict[str, Any]:
    """Execute full clean-split training, temperature scaling, OOD gating, and evaluation."""
    root = find_project_root(project_root)
    tf.keras.utils.set_random_seed(SEED)
    class_names = load_class_names(root)
    num_classes = len(class_names)

    clean_dir = root / "results" / "v2_clean"
    if not (clean_dir / "train_split_clean.csv").exists():
        split_summary = build_clean_splits(root, seed=SEED)
    else:
        with open(clean_dir / "split_audit_summary.json", "r", encoding="utf-8") as handle:
            split_summary = json.load(handle)

    train_df = pd.read_csv(clean_dir / "train_split_clean.csv")
    val_df = pd.read_csv(clean_dir / "validation_split_clean.csv")
    test_df = pd.read_csv(clean_dir / "test_split_clean.csv")

    train_paths = train_df["image_path"].tolist()
    val_paths = val_df["image_path"].tolist()
    test_paths = test_df["image_path"].tolist()

    train_y = train_df["label"].to_numpy(dtype=np.int64)
    val_y = val_df["label"].to_numpy(dtype=np.int64)
    test_y = test_df["label"].to_numpy(dtype=np.int64)

    train_ds = _make_dataset(train_paths, train_y, num_classes, training=True)
    train_eval_ds = _make_dataset(train_paths, train_y, num_classes, training=False)
    val_ds = _make_dataset(val_paths, val_y, num_classes, training=False)
    test_ds = _make_dataset(test_paths, test_y, num_classes, training=False)

    v2_model_dir = root / "model" / "v2"
    v2_model_dir.mkdir(parents=True, exist_ok=True)
    tmp_weights = v2_model_dir / "_best_stage.weights.h5"

    train_model, core_classifier, base_model, imagenet_gate = _build_models(num_classes)

    # Stage 1: Frozen backbone head warmup
    print("=== Stage 1: Training Classifier Head (Frozen EfficientNetB0) ===")
    train_model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss=keras.losses.CategoricalCrossentropy(label_smoothing=0.05),
        metrics=["accuracy"],
    )
    callbacks_1 = [
        keras.callbacks.ModelCheckpoint(
            filepath=str(tmp_weights),
            monitor="val_loss",
            mode="min",
            save_best_only=True,
            save_weights_only=True,
            verbose=1,
        ),
        keras.callbacks.EarlyStopping(monitor="val_loss", mode="min", patience=5, restore_best_weights=True),
        keras.callbacks.CSVLogger(str(clean_dir / "v2_stage1_history.csv"), append=False),
    ]
    train_model.fit(train_ds, validation_data=val_ds, epochs=STAGE1_EPOCHS, callbacks=callbacks_1, verbose=1)
    if tmp_weights.exists():
        train_model.load_weights(str(tmp_weights))

    # Stage 2: Fine-tune top 40 layers of EfficientNetB0 (keep BatchNorm frozen)
    print("=== Stage 2: Fine-Tuning Top EfficientNetB0 Blocks ===")
    base_model.trainable = True
    for layer in base_model.layers[:-40]:
        layer.trainable = False
    for layer in base_model.layers:
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False

    train_model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-4),
        loss=keras.losses.CategoricalCrossentropy(label_smoothing=0.05),
        metrics=["accuracy"],
    )
    callbacks_2 = [
        keras.callbacks.ModelCheckpoint(
            filepath=str(tmp_weights),
            monitor="val_loss",
            mode="min",
            save_best_only=True,
            save_weights_only=True,
            verbose=1,
        ),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", mode="min", factor=0.5, patience=3, min_lr=1e-6, verbose=1),
        keras.callbacks.EarlyStopping(monitor="val_loss", mode="min", patience=6, restore_best_weights=True, verbose=1),
        keras.callbacks.CSVLogger(str(clean_dir / "v2_stage2_history.csv"), append=False),
    ]
    train_model.fit(train_ds, validation_data=val_ds, epochs=STAGE2_EPOCHS, callbacks=callbacks_2, verbose=1)
    if tmp_weights.exists():
        train_model.load_weights(str(tmp_weights))
        tmp_weights.unlink(missing_ok=True)

    # Save standalone inference artifacts (do NOT overwrite v1 best_cnn_optimized.keras)
    core_classifier.save(str(v2_model_dir / "plant_classifier_v2.keras"))
    imagenet_gate.save(str(v2_model_dir / "imagenet_gate_v2.keras"))

    # Fit OOD Gate & Temperature Scaling on train+val ONLY
    cal_config, stats_arrays = _fit_ood_and_calibration(
        core_classifier=core_classifier,
        imagenet_gate=imagenet_gate,
        train_eval_ds=train_eval_ds,
        train_y=train_y,
        val_ds=val_ds,
        val_y=val_y,
        num_classes=num_classes,
    )
    np.savez_compressed(str(v2_model_dir / "ood_stats.npz"), **stats_arrays)
    with open(v2_model_dir / "calibration_and_ood.json", "w", encoding="utf-8") as handle:
        json.dump(cal_config, handle, indent=2)

    from training.evaluate_v2 import evaluate_saved_v2

    return evaluate_saved_v2(root)


if __name__ == "__main__":
    train_and_evaluate_v2()
