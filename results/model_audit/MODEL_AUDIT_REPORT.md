# PlantID Technical Audit Report (`MODEL_AUDIT_REPORT.md`)

**Project:** PlantID — AI-Powered Medicinal Plant Identification  
**Scope:** End-to-end audit of training artifacts, class index mappings, preprocessing, backend/frontend integration, full 892-image held-out test evaluation, dataset quality/leakage, external OOD readiness, and confidence calibration.

---

## Executive Summary — Why a 90.25% Validation Model Fails on Uploaded Photos

Running the complete diagnostic audit (`results/model_audit/`) proves empirically that your real-world deployment failures (`Human -> Tulasi 72.70%`, `Neem -> Nithyapushpa 76.21%`, `Aloe Vera -> Rose`, `Pepper 98.89%`, `Rose 79.86%`) are **not** caused by a reversed `class_names.json`, double `/255` normalization, or loading the wrong `.keras` file:

1. **In-Distribution Performance Looks High (`89.57%` Test Accuracy), Yet Real-World Uploads Fail Due to Domain Shift & Zero OOD Rejection (Hypotheses G & H — Critical):**
   - On the untouched held-out test split (`n = 892`), `best_cnn_optimized.keras` achieves **`89.574%` top-1 accuracy** (`799/892` correct, `93` incorrect), **`98.5426%` top-3 accuracy**, **`89.6157%` balanced accuracy**, **`0.8949` macro F1**, and **`0.3452` test loss**.
   - However, the final `Dense(40, activation="softmax")` layer is a closed-set classifier with **no plant-vs-non-plant gate and no OOD detector**, forcing human photos, household objects, unsupported species, and real-world cluttered leaf photos into one of the 40 medicinal leaf classes.
2. **Dataset Leakage Inflates In-Distribution Validation & Test Metrics (Hypothesis E — High):**
   - Auditing all `5,945` dataset images confirms **`57` exact SHA-256 duplicate pairs** (`26` spanning across splits, affecting **`11` unique test images**) and **`909` perceptual `phash` near-duplicate pairs** (`525` at Hamming distance `0`; `419` spanning across splits, affecting **`172` unique test images**). Total cross-split leakage pairs = **`445`**.
3. **Cross-Class Near-Duplicates & Confused Species (Hypothesis F — High):**
   - `44` perceptual near-duplicate pairs exist **across different class folders** (e.g., `Ganike` vs `Nagadali`), directly aligning with held-out test errors (`Nagadali -> Ganike` occurs `4` times in the test set at up to `93.78%` confidence, e.g., `Nagadali/2395.jpg` at `93.78%`, `Nagadali/2320.jpg` at `92.29%`).
4. **Why Raising Confidence Thresholds Will Not Fix Real-World Uploads (`confidence_analysis.csv` — Critical Insight):**
   - On the in-distribution test set, calibrated `ECE` is `0.0558` (`0.0522` on validation), and thresholding at `>= 0.80` yields `99.07%` selective accuracy on validation (`72.65%` coverage) and `98.22%` on test (`69.39%` coverage). On the reliability diagram, the model is actually slightly **underconfident** on dataset images (`84.00%` mean softmax vs `89.57%` accuracy on test).
   - Crucially, **`11.83%` of in-distribution test errors already exceed `80%` confidence** (up to `95.92%` on `Ashwagandha/2244.jpg -> Pepper`), and **OOD / domain-shifted uploads regularly trigger `72.70%–98.89%` softmax confidence**, proving that threshold tuning alone cannot protect against OOD or domain shift.
5. **Minor Decode / EXIF Divergence Between Training and FastAPI (`preprocessing_comparison.json` & `inference_consistency.csv`):**
   - `utils/preprocessing.py` matches training `load_image` identically (`max_abs_tensor_diff = 0.0`, no double normalization).
   - However, FastAPI (`app/routes/prediction.py`) decodes via PIL + `ImageOps.exif_transpose` -> temporary `.png` instead of direct `tf.io.decode_jpeg`. For normal `orientation=1` images, minor PNG/JPEG decode variance (`~2.7` pixel diff, `0.002–0.054` prob diff) flipped `2/30` boundary predictions (`Pepper/5234.jpg`, `Tulasi/3531.jpg`), while for `12` dataset images with EXIF orientation `6` or `8`, EXIF transposition rotated the image relative to training (`max_abs_tensor_diff = 234.76`, `max_prob_diff = 0.6153`).

---

## Phase-by-Phase Observed Results

### Phase 1: Model Artifact Identity (`model_identity_report.json`)
- **Paths match:** Training target and `utils/predictor.py` both point to `model/best_cnn_optimized.keras`.
- **SHA-256 identical:** `899b3ceae9be7af473306401352b385c602c3323ab42f6bd4643750f9e6b9cae`.
- **`class_names.json` SHA-256:** `b00b65b9758f30763dd82675cdacae655e78096203efac00c3304cfd61caf917`.
- **Architecture:** `Optimized_Plant_Identification_CNN`, `428,296` params, `input_shape=(None, 128, 128, 3)`, `output_shape=(None, 40)`, internal `optimized_augmentation` + `Rescaling(1./255)` layer.

### Phase 2: Class Index Mapping (`class_mapping_report.csv`)
- All `40/40` sorted folder names match `model/class_names.json` indices `0..39` identically.
- `0` split-row mismatches across all `5,945` rows in `train_split.csv`, `validation_split.csv`, and `test_split.csv`.
- All `40/40` classes exist in live Supabase `public.plants` and `frontend/src/utils/plantFormatting.js`.

### Phase 3: Preprocessing Verification (`preprocessing_comparison.json`)
- `double_normalization_detected`: `false` (`pixel_value_range_preserved_0_255`: `true`).
- `inference_augmentation_inactive_max_diff`: `0.0` (augmentation layer cleanly off at inference).
- `train_vs_utils_max_abs_tensor_diff`: `0.0`.
- `train_vs_fastapi_png_max_abs_tensor_diff`: `234.7567` (driven by `12` images with EXIF orientation `6` [`11`] or `8` [`1`]; `5,933` images have EXIF orientation `1`).

### Phase 4: End-to-End Inference Consistency (`inference_consistency.csv`)
- Evaluated `30` held-out test images (`5` each for `Aloevera`, `Neem`, `Rose`, `Pepper`, `Tulasi`, `Nithyapushpa`).
- **Direct Keras vs `PlantPredictor` vs `PlantService`:** `100%` identical predictions & confidences; live DB `class_name` returned `30/30` (`200 OK` on FastAPI `/predict`).
- **Direct Keras vs FastAPI `/predict`:** `28/30` (`93.33%`) exact class agreement; `2/30` low-margin flips (`Pepper/5234.jpg`: `Raktachandini 61.17% -> Pepper 60.95%`; `Tulasi/3531.jpg`: `Tulasi 49.14% -> Aloevera 48.56%`) due to PIL/EXIF/PNG decode differences.

### Phase 5: Full Held-Out Test Evaluation (`test_metrics.json`, `classification_report.csv`, `confusion_matrix.png`, `misclassification_analysis.csv`)
- **Evaluated images:** `892` (`0` missing) — `799` correct, `93` incorrect.
- **Accuracy:** `89.574%` | **Top-3 Accuracy:** `98.5426%` | **Balanced Accuracy:** `89.6157%`
- **Loss:** `0.3452` | **Macro Precision:** `0.9072` | **Macro Recall:** `0.8962` | **Macro F1:** `0.8949` | **Weighted F1:** `0.8945`
- **Confidence on Correct (`n=799`):** mean `87.22%`, median `94.87%`, `76.10%` >= `80%`.
- **Confidence on Incorrect (`n=93`):** mean `56.35%`, median `54.61%`, `11.83%` >= `80%`, max `95.92%` (`Ashwagandha/2244.jpg -> Pepper`).
- **Top Confused Pairs:** `Avacado -> Betel_Nut` (`6`), `Henna -> Basale` (`6`), `Gauva -> Neem` (`5`), `Nagadali -> Ganike` (`4`), `Amruta_Balli -> Brahmi` (`3`), `Amruta_Balli -> Jasmine` (`3`).
- **Lowest F1 Classes:** `Amruta_Balli` (`0.6667`), `Henna` (`0.6667`), `Gauva` (`0.7692`), `Aloevera` (`0.8000`), `Betel_Nut` (`0.8000`).

### Phase 6: Dataset Quality & Leakage (`dataset_quality_summary.json`, `duplicate_images.csv`, `cross_split_duplicates.csv`)
- `5,945` images scanned, `0` corrupted, `0` below `128px`, class imbalance ratio `1.6261` (`115`–`187` per class).
- **Exact SHA-256 duplicates:** `57` pairs (`0` cross-class, `26` cross-split, affecting `11` unique test images).
- **Perceptual `phash` near-duplicates (`dist <= 5`):** `909` pairs (`525` at `dist=0`, `44` cross-class, `419` cross-split, affecting `172` unique test images).
- **Total cross-split leakage pairs:** `445`.

### Phase 7 & 8: External Evaluation & Confidence Reliability (`external_evaluation_status.json`, `confidence_summary.json`, `confidence_analysis.csv`)
- **External / OOD Folders (`0` images supplied yet):** Pipeline ready; no fabricated external scores written.
- **Validation Calibration (`n=892`):** Accuracy `0.9025`, Mean Max Softmax `0.8503`, `ECE` `0.0522`, `MCE` `0.1440`, Brier `0.1445`, NLL `0.3352`.
- **Test Calibration (`n=892`):** Accuracy `0.8957`, Mean Max Softmax `0.8400`, `ECE` `0.0558`, `MCE` `0.2770`, Brier `0.1604`, NLL `0.3452`.

---

## Phase 11: Root Cause Analysis Summary

| Hypothesis | Verdict | Severity | Summary of Evidence | Retrain Needed? |
|---|---|---|---|---|
| **A. Wrong class mapping** | **Ruled Out** | None | 40/40 exact match across `class_names.json`, splits, DB, and frontend. | No |
| **B. Wrong preprocessing** | **Mostly Ruled Out (Minor EXIF diff)** | Low | `0.0` tensor diff between training & `utils/preprocessing.py`; `12` dataset images have EXIF rotation `6`/`8` ignored in training; PIL->PNG causes small boundary noise (`2/30` flips). | Normalize EXIF before retraining |
| **C. Wrong model artifact** | **Ruled Out** | None | Deployed and trained `best_cnn_optimized.keras` share exact SHA-256. | No |
| **D. Backend/Frontend error** | **Ruled Out** | None | `Direct Keras == PlantPredictor == PlantService` (`100%`); FastAPI returns exact `200` contract & DB rows. | No |
| **E. Dataset leakage** | **Confirmed** | **High** | `445` cross-split duplicate/near-duplicate pairs (`11` exact + `172` near-duplicate test images leaked). | **Yes** |
| **F. Dataset labeling errors** | **Confirmed** | **High** | `44` cross-class near-duplicate pairs (e.g., `Ganike`/`Nagadali`). | **Yes** |
| **G. Poor generalization** | **Confirmed** | **Critical** | 428K-param scratch CNN at `128x128` fails outside clean dataset lighting/background domain. | **Yes** |
| **H. Closed-set OOD failure** | **Confirmed** | **Critical** | `Dense(40, softmax)` forces human photos and unsupported species into medicinal classes. | **Yes** |
| **I. Calibration limits** | **Confirmed** | **High** | ID curve is slightly underconfident (`ECE ~0.055`), yet OOD/wrong inputs still hit `72–99%` softmax, defeating simple confidence thresholds. | **Yes** (combine calibration + OOD gate) |

---

## Phase 12: Recommended Next Model Strategy

1. **Do NOT adjust confidence thresholds as a standalone fix** — your own uploaded OOD errors (`72.70%`, `76.21%`, `79.86%`, `98.89%`) already fall inside or above high-confidence ID ranges (`>= 75%` where ID accuracy is `97.6%–98.7%`).
2. **Clean & Re-Split the Dataset (`duplicate_images.csv`):** Remove exact duplicates, resolve the `44` cross-class near-duplicates (starting with `Ganike`/`Nagadali`), apply EXIF orientation during training load, and rebuild splits using group-aware splitting so near-duplicates cannot leak across train/val/test.
3. **Add a Dedicated Plant-vs-Non-Plant Gate + OOD Rejection:** Reject non-plant photographs (humans, objects, scenes) upstream and compute penultimate-layer cosine/Mahalanobis/energy OOD scores to flag unsupported plants rather than forcing a 40-class softmax choice.
4. **Upgrade Classifier to Pretrained Transfer Learning (`EfficientNetB0` or `MobileNetV2` at `224x224`):** Train with ImageNet weights, strong lighting/background/scale augmentation, and real-world leaf photographs to overcome domain shift.
5. **Apply Temperature Scaling Post-Hoc:** Fit calibration temperature on the clean validation split after retraining, then validate using **real manually labeled external, non-plant, and unsupported-plant photographs** in `dataset/external_test_dataset/`, `dataset/non_plant_test_dataset/`, and `dataset/unsupported_plant_test_dataset/`.
