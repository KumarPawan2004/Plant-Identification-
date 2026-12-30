"""Run the complete PlantID technical audit across Phases 1 through 8 and save results/model_audit/ artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from audit.common import find_project_root
from audit.phase1_4_pipeline_audit import run_all_phases_1_to_4
from audit.phase5_test_eval import run_phase5_test_evaluation
from audit.phase6_dataset_audit import run_phase6_dataset_audit
from audit.phase7_8_external_and_calibration import (
    run_phase7_external_evaluation,
    run_phase8_confidence_analysis,
)


def main() -> None:
    """Execute all audit phases sequentially and emit a compact summary."""
    root = find_project_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    print("=== PlantID Technical Audit Starting ===")
    p1_4 = run_all_phases_1_to_4(root)
    print("Completed Phases 1-4 (model identity, class mapping, preprocessing, inference consistency).")

    p5 = run_phase5_test_evaluation(root)
    print(
        f"Completed Phase 5 (test evaluation): n={p5['test_evaluated_images']}, "
        f"acc={p5['test_accuracy_pct']}%, top3={p5['top_3_accuracy_pct']}%"
    )

    p6 = run_phase6_dataset_audit(root)
    print(
        f"Completed Phase 6 (dataset audit): valid={p6['valid_images']}, "
        f"exact_dup_pairs={p6['exact_sha256_duplicate_pairs']}, "
        f"phash_pairs={p6['perceptual_near_duplicate_pairs']}, "
        f"cross_split_pairs={p6['total_cross_split_leakage_pairs']}"
    )

    p7 = run_phase7_external_evaluation(root)
    print(f"Completed Phase 7 (external evaluation): status={p7['status']}")

    p8 = run_phase8_confidence_analysis(root)
    print(
        f"Completed Phase 8 (confidence reliability): "
        f"val_ECE={p8['validation_calibration']['ece_10_bins']}, "
        f"test_ECE={p8['test_calibration']['ece_10_bins']}"
    )

    overview = {
        "phases_1_to_4": p1_4,
        "phase_5_summary": {
            k: p5[k]
            for k in (
                "test_evaluated_images",
                "test_accuracy_pct",
                "test_loss",
                "balanced_accuracy_pct",
                "macro_f1",
                "top_3_accuracy_pct",
            )
        },
        "phase_6_summary": p6,
        "phase_7_summary": p7,
        "phase_8_summary": p8,
    }
    print(json.dumps(overview, indent=2))
    print("=== Audit Outputs Saved Under results/model_audit/ ===")


if __name__ == "__main__":
    main()
