"""Build leakage-free, deduplicated, group-stratified train/validation/test splits under results/v2_clean/."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import imagehash
import numpy as np
import pandas as pd
from PIL import Image

from audit.common import find_project_root, load_class_names, sha256_file


class _UnionFind:
    """Disjoint-set structure for clustering near-duplicate images."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _assign_group_splits(
    df: pd.DataFrame,
    seed: int = 42,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
) -> pd.Series:
    """Split ~70% train / ~15% val / ~15% test per class without breaking any phash cluster."""
    rng = np.random.default_rng(seed)
    split_names = pd.Series(index=df.index, dtype="object")

    for _, cls_df in df.groupby("label", sort=True):
        cluster_groups = list(cls_df.groupby("cluster_id", sort=True))
        order = rng.permutation(len(cluster_groups))
        shuffled = [cluster_groups[i] for i in order]

        total_cls = len(cls_df)
        target_test = max(1, round(total_cls * test_ratio))
        target_val = max(1, round(total_cls * val_ratio))

        if len(shuffled) < 3:
            raise RuntimeError(f"Class has fewer than 3 perceptual clusters: {cls_df['class_name'].iloc[0]}")

        test_count = 0
        val_count = 0
        idx_cursor = 0

        # Reserve smallest-overhead prefixes cleanly while always keeping >= 1 cluster for val and train
        while idx_cursor < len(shuffled) - 2 and (test_count == 0 or test_count < target_test):
            c_idx = shuffled[idx_cursor][1].index
            split_names.loc[c_idx] = "test"
            test_count += len(c_idx)
            idx_cursor += 1

        while idx_cursor < len(shuffled) - 1 and (val_count == 0 or val_count < target_val):
            c_idx = shuffled[idx_cursor][1].index
            split_names.loc[c_idx] = "validation"
            val_count += len(c_idx)
            idx_cursor += 1

        while idx_cursor < len(shuffled):
            c_idx = shuffled[idx_cursor][1].index
            split_names.loc[c_idx] = "train"
            idx_cursor += 1

    return split_names


def build_clean_splits(
    project_root: Path | None = None,
    phash_cluster_threshold: int = 5,
    cross_class_exclude_threshold: int = 2,
    seed: int = 42,
) -> dict[str, Any]:
    """Create deduplicated, conflict-filtered, perceptual-group splits in results/v2_clean/."""
    root = find_project_root(project_root)
    class_names = load_class_names(root)
    class_to_idx = {name: idx for idx, name in enumerate(class_names)}

    dataset_dir = root / "dataset" / "Medicinal plant dataset"
    out_dir = root / "results" / "v2_clean"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_records: list[dict[str, Any]] = []
    seen_sha: dict[str, str] = {}
    excluded_exact_rows: list[dict[str, Any]] = []
    corrupted_rows: list[dict[str, Any]] = []

    for cls_name in class_names:
        cls_dir = dataset_dir / cls_name
        if not cls_dir.is_dir():
            raise FileNotFoundError(f"Expected class directory missing: {cls_dir}")
        for img_path in sorted(cls_dir.iterdir()):
            if not img_path.is_file():
                continue
            try:
                sha = sha256_file(img_path)
                with Image.open(img_path) as img:
                    img.verify()
                with Image.open(img_path) as img:
                    phash_obj = imagehash.phash(img.convert("RGB"))
                    width, height = img.size
            except Exception as exc:
                corrupted_rows.append(
                    {"image_path": str(img_path), "class_name": cls_name, "error": str(exc)}
                )
                continue

            if sha in seen_sha:
                excluded_exact_rows.append(
                    {
                        "image_path": str(img_path),
                        "class_name": cls_name,
                        "canonical_path": seen_sha[sha],
                        "sha256": sha,
                        "reason": "exact_sha256_duplicate",
                    }
                )
                continue

            seen_sha[sha] = str(img_path)
            raw_records.append(
                {
                    "image_path": str(img_path),
                    "class_name": cls_name,
                    "label": class_to_idx[cls_name],
                    "sha256": sha,
                    "phash": phash_obj,
                    "phash_hex": str(phash_obj),
                    "width": int(width),
                    "height": int(height),
                }
            )

    # Identify cross-class perceptual collisions (Hamming distance <= cross_class_exclude_threshold)
    n_unique = len(raw_records)
    phash_mat = np.array([r["phash"].hash.flatten() for r in raw_records], dtype=np.uint8)
    cross_class_flagged_indices: set[int] = set()
    cross_class_rows: list[dict[str, Any]] = []

    for i in range(n_unique - 1):
        dists = np.sum(phash_mat[i + 1 :] != phash_mat[i], axis=1)
        matches = np.where(dists <= cross_class_exclude_threshold)[0]
        for offset in matches:
            j = i + 1 + int(offset)
            if raw_records[i]["class_name"] != raw_records[j]["class_name"]:
                cross_class_flagged_indices.add(i)
                cross_class_flagged_indices.add(j)
                cross_class_rows.append(
                    {
                        "image_a_path": raw_records[i]["image_path"],
                        "image_a_class": raw_records[i]["class_name"],
                        "image_b_path": raw_records[j]["image_path"],
                        "image_b_class": raw_records[j]["class_name"],
                        "hamming_distance": int(dists[offset]),
                        "reason": f"cross_class_phash_le_{cross_class_exclude_threshold}",
                    }
                )

    clean_records = [
        rec for idx, rec in enumerate(raw_records) if idx not in cross_class_flagged_indices
    ]

    # Cluster remaining within-class near-duplicates (phash Hamming distance <= phash_cluster_threshold)
    n_clean = len(clean_records)
    clean_mat = np.array([r["phash"].hash.flatten() for r in clean_records], dtype=np.uint8)
    uf = _UnionFind(n_clean)
    for i in range(n_clean - 1):
        dists = np.sum(clean_mat[i + 1 :] != clean_mat[i], axis=1)
        matches = np.where(dists <= phash_cluster_threshold)[0]
        for offset in matches:
            j = i + 1 + int(offset)
            if clean_records[i]["class_name"] == clean_records[j]["class_name"]:
                uf.union(i, j)

    clean_df = pd.DataFrame(
        [
            {
                "image_path": rec["image_path"],
                "class_name": rec["class_name"],
                "label": rec["label"],
                "sha256": rec["sha256"],
                "phash_hex": rec["phash_hex"],
                "cluster_id": f"{rec['class_name']}_c{uf.find(idx)}",
            }
            for idx, rec in enumerate(clean_records)
        ]
    )

    clean_df["split"] = _assign_group_splits(clean_df, seed=seed)

    train_df = clean_df[clean_df["split"] == "train"].reset_index(drop=True)
    val_df = clean_df[clean_df["split"] == "validation"].reset_index(drop=True)
    test_df = clean_df[clean_df["split"] == "test"].reset_index(drop=True)

    # Verify zero cross-split cluster leakage and full 40-class coverage in all splits
    train_clusters = set(train_df["cluster_id"])
    val_clusters = set(val_df["cluster_id"])
    test_clusters = set(test_df["cluster_id"])
    cluster_overlap = (
        len(train_clusters & val_clusters)
        + len(train_clusters & test_clusters)
        + len(val_clusters & test_clusters)
    )
    if cluster_overlap != 0:
        raise RuntimeError(f"Group split integrity failed: overlapping clusters={cluster_overlap}")

    for s_name, s_df in (("train", train_df), ("validation", val_df), ("test", test_df)):
        if s_df["label"].nunique() != len(class_names):
            raise RuntimeError(
                f"Split {s_name} missing classes ({s_df['label'].nunique()} != {len(class_names)})"
            )

    train_df.to_csv(out_dir / "train_split_clean.csv", index=False)
    val_df.to_csv(out_dir / "validation_split_clean.csv", index=False)
    test_df.to_csv(out_dir / "test_split_clean.csv", index=False)
    pd.DataFrame(excluded_exact_rows).to_csv(out_dir / "excluded_exact_duplicates.csv", index=False)
    pd.DataFrame(cross_class_rows).to_csv(out_dir / "excluded_cross_class_conflicts.csv", index=False)

    summary = {
        "original_total_scanned": n_unique + len(excluded_exact_rows) + len(corrupted_rows),
        "corrupted_excluded": len(corrupted_rows),
        "exact_duplicates_collapsed": len(excluded_exact_rows),
        "cross_class_conflict_pairs": len(cross_class_rows),
        "cross_class_conflict_images_excluded": len(cross_class_flagged_indices),
        "clean_images_retained": int(len(clean_df)),
        "unique_perceptual_clusters": int(clean_df["cluster_id"].nunique()),
        "cross_split_cluster_overlap": cluster_overlap,
        "train_count": int(len(train_df)),
        "validation_count": int(len(val_df)),
        "test_count": int(len(test_df)),
        "classes_in_train": int(train_df["label"].nunique()),
        "classes_in_validation": int(val_df["label"].nunique()),
        "classes_in_test": int(test_df["label"].nunique()),
        "phash_cluster_threshold": phash_cluster_threshold,
        "cross_class_exclude_threshold": cross_class_exclude_threshold,
        "seed": seed,
    }
    with open(out_dir / "split_audit_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return summary


if __name__ == "__main__":
    print(json.dumps(build_clean_splits(), indent=2))
