"""Phase 6 Diagnostic Audit: Dataset quality, exact SHA-256 duplicates, perceptual near-duplicates, and cross-split leakage."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import imagehash
import numpy as np
import pandas as pd
from PIL import Image

from audit.common import (
    ensure_audit_dir,
    find_project_root,
    load_splits,
    sha256_file,
)


def _build_split_lookup(splits: dict[str, pd.DataFrame]) -> dict[str, tuple[str, int]]:
    """Map resolved path strings to (split_name, label)."""
    lookup: dict[str, tuple[str, int]] = {}
    for split_name, df in splits.items():
        for row in df.itertuples():
            lookup[str(Path(row.resolved_path).resolve())] = (split_name, int(row.label))
    return lookup


def run_phase6_dataset_audit(
    project_root: Path | None = None,
    phash_threshold: int = 5,
) -> dict[str, Any]:
    """Audit all dataset images for corruption, exact duplicates, perceptual near-duplicates, and cross-split leakage."""
    root = find_project_root(project_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    audit_dir = ensure_audit_dir(root)

    dataset_dir = root / "dataset" / "Medicinal plant dataset"
    splits = load_splits(root)
    split_lookup = _build_split_lookup(splits)

    records: list[dict[str, Any]] = []
    corrupted_files: list[dict[str, Any]] = []
    sha_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for class_dir in sorted([p for p in dataset_dir.iterdir() if p.is_dir()]):
        cls_name = class_dir.name
        for img_path in sorted(class_dir.iterdir()):
            if not img_path.is_file():
                continue
            resolved_key = str(img_path.resolve())
            split_name, split_label = split_lookup.get(resolved_key, ("unassigned", -1))

            try:
                file_sha = sha256_file(img_path)
                file_size = img_path.stat().st_size
                with Image.open(img_path) as img:
                    img.verify()
                with Image.open(img_path) as img:
                    width, height = img.size
                    mode = img.mode
                    fmt = img.format
                    phash_val = imagehash.phash(img.convert("RGB"))
                rec = {
                    "image_path": str(img_path),
                    "image_name": img_path.name,
                    "class_name": cls_name,
                    "split": split_name,
                    "split_label": split_label,
                    "sha256": file_sha,
                    "phash": phash_val,
                    "phash_hex": str(phash_val),
                    "width": int(width),
                    "height": int(height),
                    "aspect_ratio": round(width / height, 4) if height else None,
                    "mode": mode,
                    "format": fmt,
                    "size_bytes": int(file_size),
                }
                records.append(rec)
                sha_groups[file_sha].append(rec)
            except Exception as exc:
                corrupted_files.append(
                    {
                        "image_path": str(img_path),
                        "class_name": cls_name,
                        "split": split_name,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )

    duplicate_rows: list[dict[str, Any]] = []
    cross_split_rows: list[dict[str, Any]] = []

    exact_group_id = 0
    exact_groups_count = 0
    exact_cross_class_groups = 0
    exact_cross_split_groups = 0

    for sha_val, items in sha_groups.items():
        if len(items) < 2:
            continue
        exact_group_id += 1
        exact_groups_count += 1
        classes = sorted({x["class_name"] for x in items})
        splits_in_group = sorted({x["split"] for x in items})
        is_cross_class = len(classes) > 1
        is_cross_split = len([s for s in splits_in_group if s != "unassigned"]) > 1
        if is_cross_class:
            exact_cross_class_groups += 1
        if is_cross_split:
            exact_cross_split_groups += 1

        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                row = {
                    "duplicate_type": "exact_sha256",
                    "group_id": f"exact_{exact_group_id}",
                    "hamming_distance": 0,
                    "same_class": a["class_name"] == b["class_name"],
                    "cross_split": a["split"] != b["split"],
                    "image_a_path": a["image_path"],
                    "image_a_class": a["class_name"],
                    "image_a_split": a["split"],
                    "image_b_path": b["image_path"],
                    "image_b_class": b["class_name"],
                    "image_b_split": b["split"],
                    "sha256_a": a["sha256"],
                    "sha256_b": b["sha256"],
                }
                duplicate_rows.append(row)
                if row["cross_split"]:
                    cross_split_rows.append(row)

    # Vectorized perceptual hash Hamming comparison (excluding already recorded exact SHA-256 pairs)
    phash_matrix = np.array([r["phash"].hash.flatten() for r in records], dtype=np.uint8)
    n_imgs = len(records)
    near_dup_pairs = 0
    near_cross_class_pairs = 0
    near_cross_split_pairs = 0
    near_zero_dist_pairs = 0

    for idx in range(n_imgs):
        if idx + 1 >= n_imgs:
            break
        dists = np.sum(phash_matrix[idx + 1 :] != phash_matrix[idx], axis=1)
        matches = np.where(dists <= phash_threshold)[0]
        a = records[idx]
        for offset in matches:
            j = idx + 1 + int(offset)
            b = records[j]
            if a["sha256"] == b["sha256"]:
                continue
            dist = int(dists[offset])
            near_dup_pairs += 1
            if dist == 0:
                near_zero_dist_pairs += 1
            same_cls = a["class_name"] == b["class_name"]
            is_cross_split = a["split"] != b["split"]
            if not same_cls:
                near_cross_class_pairs += 1
            if is_cross_split:
                near_cross_split_pairs += 1

            row = {
                "duplicate_type": "perceptual_phash",
                "group_id": f"phash_d{dist}",
                "hamming_distance": dist,
                "same_class": same_cls,
                "cross_split": is_cross_split,
                "image_a_path": a["image_path"],
                "image_a_class": a["class_name"],
                "image_a_split": a["split"],
                "image_b_path": b["image_path"],
                "image_b_class": b["class_name"],
                "image_b_split": b["split"],
                "sha256_a": a["sha256"],
                "sha256_b": b["sha256"],
            }
            duplicate_rows.append(row)
            if is_cross_split:
                cross_split_rows.append(row)

    dup_columns = [
        "duplicate_type",
        "group_id",
        "hamming_distance",
        "same_class",
        "cross_split",
        "image_a_path",
        "image_a_class",
        "image_a_split",
        "image_b_path",
        "image_b_class",
        "image_b_split",
        "sha256_a",
        "sha256_b",
    ]
    dup_df = pd.DataFrame(duplicate_rows, columns=dup_columns)
    cross_df = pd.DataFrame(cross_split_rows, columns=dup_columns)

    dup_df.to_csv(audit_dir / "duplicate_images.csv", index=False)
    cross_df.to_csv(audit_dir / "cross_split_duplicates.csv", index=False)

    records_df = pd.DataFrame(records)
    class_counts = records_df["class_name"].value_counts()
    low_res_count = int(((records_df["width"] < 128) | (records_df["height"] < 128)).sum()) if len(records_df) else 0
    extreme_aspect_count = (
        int(((records_df["aspect_ratio"] > 2.5) | (records_df["aspect_ratio"] < 0.4)).sum())
        if len(records_df)
        else 0
    )

    test_leak_images_exact = {
        r["image_a_path"] if r["image_a_split"] == "test" else r["image_b_path"]
        for r in cross_split_rows
        if r["duplicate_type"] == "exact_sha256" and "test" in (r["image_a_split"], r["image_b_split"])
    }
    test_leak_images_near = {
        r["image_a_path"] if r["image_a_split"] == "test" else r["image_b_path"]
        for r in cross_split_rows
        if r["duplicate_type"] == "perceptual_phash" and "test" in (r["image_a_split"], r["image_b_split"])
    }

    summary = {
        "total_images_scanned": int(len(records) + len(corrupted_files)),
        "valid_images": int(len(records)),
        "corrupted_images_count": int(len(corrupted_files)),
        "corrupted_files": corrupted_files,
        "num_classes": int(records_df["class_name"].nunique()) if len(records_df) else 0,
        "min_images_per_class": int(class_counts.min()) if len(class_counts) else 0,
        "max_images_per_class": int(class_counts.max()) if len(class_counts) else 0,
        "class_imbalance_ratio": round(float(class_counts.max() / class_counts.min()), 4) if len(class_counts) else None,
        "low_resolution_lt_128px_count": low_res_count,
        "extreme_aspect_ratio_count": extreme_aspect_count,
        "exact_sha256_duplicate_groups": exact_groups_count,
        "exact_sha256_duplicate_pairs": int((dup_df["duplicate_type"] == "exact_sha256").sum()),
        "exact_cross_class_groups": exact_cross_class_groups,
        "exact_cross_split_groups": exact_cross_split_groups,
        "perceptual_phash_threshold": phash_threshold,
        "perceptual_near_duplicate_pairs": near_dup_pairs,
        "perceptual_zero_distance_pairs": near_zero_dist_pairs,
        "perceptual_cross_class_pairs": near_cross_class_pairs,
        "perceptual_cross_split_pairs": near_cross_split_pairs,
        "total_cross_split_leakage_pairs": int(len(cross_df)),
        "unique_test_images_with_exact_cross_split_duplicate": len(test_leak_images_exact),
        "unique_test_images_with_near_cross_split_duplicate": len(test_leak_images_near),
    }

    with open(audit_dir / "dataset_quality_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_phase6_dataset_audit(), indent=2))
