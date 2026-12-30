"""Shared utilities for the PlantID technical audit scripts and notebooks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


IMG_SIZE = (128, 128)
EXPECTED_SPLITS = ("train_split.csv", "validation_split.csv", "test_split.csv")


def find_project_root(start_path: Path | None = None) -> Path:
    """Locate the Plant_Identification project root directory."""
    candidates = []
    if start_path is not None:
        candidates.append(Path(start_path).resolve())
    candidates.append(Path(__file__).resolve().parent)
    candidates.append(Path.cwd().resolve())

    for base in candidates:
        for current in [base, *base.parents]:
            if (current / "model" / "class_names.json").exists() and (current / "results").exists():
                return current
    raise FileNotFoundError(
        "Could not locate Plant_Identification project root containing model/class_names.json and results/."
    )


def ensure_audit_dir(project_root: Path) -> Path:
    """Ensure results/model_audit/ exists and return its Path."""
    audit_dir = project_root / "results" / "model_audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    return audit_dir


def sha256_file(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with open(file_path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def load_class_names(project_root: Path) -> list[str]:
    """Load the authoritative class_names list from model/class_names.json."""
    with open(project_root / "model" / "class_names.json", "r", encoding="utf-8") as handle:
        names = json.load(handle)
    if not isinstance(names, list) or not all(isinstance(x, str) for x in names):
        raise ValueError("model/class_names.json must be a JSON array of strings.")
    return names


def resolve_dataset_image_path(raw_path: str, project_root: Path) -> Path:
    """Resolve an image_path from split CSVs on the current machine."""
    normalized = str(raw_path).replace("\\", "/")
    direct = Path(normalized)
    if direct.exists():
        return direct

    parts = Path(normalized).parts
    if len(parts) >= 2:
        candidate = project_root / "dataset" / "Medicinal plant dataset" / parts[-2] / parts[-1]
        if candidate.exists():
            return candidate

    rel_candidate = project_root / normalized
    if rel_candidate.exists():
        return rel_candidate

    return direct


def load_splits(project_root: Path) -> dict[str, pd.DataFrame]:
    """Load train, validation, and test split DataFrames with resolved paths."""
    splits: dict[str, pd.DataFrame] = {}
    results_dir = project_root / "results"
    for split_key, filename in (
        ("train", "train_split.csv"),
        ("validation", "validation_split.csv"),
        ("test", "test_split.csv"),
    ):
        csv_path = results_dir / filename
        df = pd.read_csv(csv_path)
        df["folder_class"] = df["image_path"].map(lambda p: Path(str(p).replace("\\", "/")).parent.name)
        df["resolved_path"] = df["image_path"].map(lambda p: str(resolve_dataset_image_path(p, project_root)))
        df["exists"] = df["resolved_path"].map(lambda p: Path(p).exists())
        splits[split_key] = df
    return splits


def notebook_preprocess_image(image_path: str | Path) -> Any:
    """Replicate 02_CNN_Model_Training.ipynb load_image preprocessing exactly."""
    import tensorflow as tf

    raw_bytes = tf.io.read_file(str(image_path))
    try:
        image = tf.io.decode_jpeg(raw_bytes, channels=3)
    except tf.errors.InvalidArgumentError:
        image = tf.io.decode_image(raw_bytes, channels=3, expand_animations=False)
    image = tf.image.resize_with_pad(
        image,
        IMG_SIZE[0],
        IMG_SIZE[1],
        antialias=True,
    )
    return tf.expand_dims(image, axis=0)


def load_optimized_model(project_root: Path) -> Any:
    """Load model/best_cnn_optimized.keras without recompiling."""
    from tensorflow import keras

    model_path = project_root / "model" / "best_cnn_optimized.keras"
    return keras.models.load_model(str(model_path), compile=False)
