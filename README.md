# PlantID — AI-Powered Medicinal Plant Identification

**Tagline:** *Discover Nature Through Artificial Intelligence*  
**Developer:** Pawan Kumar (Software Developer)

PlantID is a full-stack medicinal plant identification web application that combines a trained TensorFlow/Keras Convolutional Neural Network (CNN) with a FastAPI REST backend, a React + Tailwind CSS v4 frontend, and a Supabase PostgreSQL botanical database covering **40 medicinal plant classes**.

---

## Features

- **Real-Time Plant Identification (`/identify`)**:
  - Drag-and-drop, file browser, and mobile camera capture support for JPEG and PNG images up to 10 MB.
  - Client-side validation, image preview, replace/remove/reset controls, and duplicate-request prevention.
  - Top-3 softmax candidate predictions with interactive Recharts comparison chart and animated confidence bar (`≥ 80%` high, `50–79%` moderate, `< 50%` low — provisional UI heuristics).
  - Live botanical dossier retrieved from Supabase (`common_name`, `scientific_name`, `family`, `description`, `traditional_uses`, `medicinal_uses`, `plant_parts_used`, `habitat`, `precautions`, `toxicity`, `reference_url`) with graceful handling of `NULL` fields.
  - Prominent safety disclaimer and closed-set 40-class notice.
  - Downloadable `.txt` prediction report, clipboard summary copy, and `localStorage` metadata-only prediction history (uploaded images are never persisted).
- **Plant Encyclopedia (`/plants`, `/plants/:className`)**:
  - Search by class name, common name, or scientific name.
  - Filter by botanical family and sort alphabetically (A–Z / Z–A).
  - Dedicated dynamic profile pages for all 40 supported species.
- **Model Performance Dashboard (`/model-performance`)**:
  - Dataset composition charts (orientation donut chart, train/validation/test split bar chart).
  - Model comparison charts and table across all 4 CNN architectures using verified metrics from `results/model_comparison.csv`.
  - Transparent "Evaluation data not available" states for artifacts not saved in `results/`.
- **About & System Architecture (`/about`)**:
  - End-to-end architecture diagram, objectives, methodology, limitations, and future improvements.
- **UX & Accessibility**:
  - Persistent light/dark theme toggle, responsive mobile navigation, backend health indicator, toast notifications, scroll-to-top button, lazy-loaded routes, and reduced-motion support.

---

## Technology Stack

### Frontend
- **React 19** + **Vite**
- **Tailwind CSS v4** (`@tailwindcss/vite`)
- **React Router DOM**
- **Axios**
- **Lucide React**
- **Recharts**
- **Framer Motion**

### Backend & ML
- **Python 3.11** + **FastAPI** + **Uvicorn**
- **Pydantic** + **Pillow** + **NumPy**
- **TensorFlow** + **Keras** (Sequential CNN, `best_cnn_optimized.keras`)

### Database
- **Supabase PostgreSQL 17.12**
- **Psycopg 3** (`psycopg[binary]`) + **python-dotenv**

---

## Architecture

```text
React Frontend (Vite + Tailwind CSS v4)
   │  Axios HTTP (JSON / multipart/form-data)
   ▼
FastAPI Backend (app/main.py, app/routes/)
   ├──► Keras Prediction Engine (utils/predictor.py + utils/preprocessing.py)
   │       └─ 128×128 RGB resize_with_pad + best_cnn_optimized.keras (loaded once at startup)
   └──► Supabase PostgreSQL (database/connection.py + database/plant_repository.py)
           └─ Parameterized queries on public.plants (40 records)
   │
   ▼
Combined PredictionResponse JSON (top-3 predictions + botanical record + safety warning)
```

---

## Folder Structure

```text
Plant_Identification/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI lifespan, CORS, / and /health endpoints
│   ├── schemas.py               # Pydantic PredictionResponse & PredictionItem schemas
│   └── routes/
│       ├── __init__.py
│       ├── plants.py            # GET /plants/ and GET /plants/{class_name}
│       └── prediction.py        # POST /predict image validation & CNN inference
├── database/
│   ├── __init__.py
│   ├── connection.py            # Supabase PostgreSQL connection via Psycopg 3
│   ├── create_database.py       # Schema creation + RLS enablement
│   ├── seed_database.py         # Initial 40 class_name seeding
│   ├── populate_plants.py       # Botanical field population script
│   ├── plant_data.json          # Structured plant metadata
│   ├── plant_repository.py      # Parameterized SQL queries
│   └── test_connection.py       # Database connectivity verification
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── components/
│   │   │   ├── charts/          # Recharts visualizations
│   │   │   ├── common/          # Button, Loader, ErrorState, EmptyState, SafetyNotice, ThemeToggle
│   │   │   ├── layout/          # Navbar, Footer
│   │   │   ├── plants/          # PlantCard, PlantGrid
│   │   │   └── prediction/      # ImageUpload, ImagePreview, PredictionResult, ConfidenceBar, TopPredictions
│   │   ├── context/             # ThemeContext, ToastContext
│   │   ├── hooks/               # useBackendHealth, usePredictionHistory, usePageTitle
│   │   ├── pages/               # Home, Identify, Encyclopedia, PlantDetails, ModelPerformance, About, NotFound
│   │   ├── services/            # Centralized Axios API client (api.js)
│   │   ├── utils/               # Formatting, confidence heuristics, ML metrics, report export
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── model/
│   ├── best_cnn_optimized.keras # Saved Optimized CNN model (Model 4)
│   └── class_names.json         # Authoritative 40-class index ordering
├── results/
│   ├── model_comparison.csv
│   └── model_comparison.png
├── utils/
│   ├── __init__.py
│   ├── plant_service.py         # Combines CNN prediction with Supabase lookup
│   ├── predictor.py             # Loads Keras model + class_names.json once
│   └── preprocessing.py         # 128×128 RGB aspect-ratio-preserving pad resize
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Dataset Statistics & Model Comparison

- **Total Images:** 5,945 (`5,945` valid, `0` corrupted, `252.39 MB`)
- **Classes:** 40 medicinal plant species (`115` min / `187` max / `148.62` avg images per class; imbalance ratio `1.63`)
- **Format & Orientation:** JPEG RGB (`5,595` landscape, `350` portrait)
- **Splits:** `4,161` training · `892` validation · `892` testing

| Model | Validation Accuracy | Validation Loss | Notes |
|---|---:|---:|---|
| Baseline CNN | 76.1211% | 0.8174 | Baseline architecture |
| CNN + Data Augmentation | 60.7623% | 1.3155 | Underfit within training budget |
| CNN + Batch Normalization | 79.3722% | 0.6631 | Improved convergence |
| **Optimized CNN (Selected)** | **90.2466%** | **0.3549** | **50 epochs, Keras Sequential API** |

*Note: A separate sample prediction experiment classified 11 out of 12 test images correctly; this is not reported as full test-set accuracy.*

---

## Environment Setup & Installation

### 1. Backend Environment Variables
Copy the root `.env.example` to `.env` and populate your Supabase credentials (never commit `.env`):
```bash
cp .env.example .env
```

### 2. Python Backend Setup
Activate your existing Python 3.11 virtual environment and ensure dependencies are installed:
```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Frontend Setup
Copy `frontend/.env.example` to `frontend/.env` (`VITE_API_URL=http://127.0.0.1:8000`) and install npm packages:
```powershell
cd frontend
npm install
```

---

## Running the Application

### Start Both Backend & Frontend Together (Recommended)
From the project root (`Plant_Identification/`):
```powershell
python run_dev.py
```
This launches FastAPI (`http://127.0.0.1:8000`) and Vite (`http://localhost:5173`) in one terminal and stops both cleanly with `Ctrl+C`.

### Start Separately — FastAPI Backend
From the project root (`Plant_Identification/`):
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend URLs:
- API Base: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

### Start the React Frontend
From `Plant_Identification/frontend/`:
```powershell
npm run dev
```
Frontend URL:
- Local Dev App: `http://localhost:5173`

### Frontend Production Build
```powershell
cd frontend
npm run lint
npm run build
```

---

## API Documentation

- `GET /` — API metadata (`message`, `version`, `model`, `total_classes`, `documentation`).
- `GET /health` — Verifies model load state and runs `SELECT 1` against Supabase PostgreSQL.
- `GET /plants/` — Returns `{ "total": 40, "plants": [...] }` ordered by `class_name`.
- `GET /plants/{class_name}` — Returns a single plant record or `404 Not Found`.
- `POST /predict` — Accepts `multipart/form-data` with field `file` (JPEG/PNG, ≤ 10 MB, ≤ 20 MP), runs Optimized CNN inference (`top_k=3`), fetches matching Supabase record, deletes temp file, and returns `PredictionResponse`.

---

## Database Setup

1. Test connection: `python -m database.test_connection`
2. Create table (`public.plants` with RLS enabled): `python -m database.create_database`
3. Seed 40 class labels: `python -m database.seed_database`
4. Populate verified botanical data: `python -m database.populate_plants`

---

## Testing Checklist

1. **Backend**:
   - `GET http://127.0.0.1:8000/health` → `200 OK` (`{"status":"healthy","database":"connected","model":"loaded"}`).
   - `GET http://127.0.0.1:8000/plants/` → `200 OK` (`total: 40`).
   - `GET http://127.0.0.1:8000/plants/Tulasi` → `200 OK`; `GET /plants/UnknownPlant` → `404`.
   - `POST http://127.0.0.1:8000/predict` with a valid test image (`file=@...`), an invalid text file (`400`), and a >10 MB payload (`413`).
2. **Frontend**:
   - Navigate through `/`, `/identify`, `/plants`, `/plants/Tulasi`, `/model-performance`, `/about`, and an unknown route (`/404`).
   - Verify drag-and-drop upload, preview, replace/remove/reset, real prediction submission, dark/light theme persistence, and production `npm run build`.

---

## Known Limitations & Security Considerations

- **Closed-set scope**: Only 40 plant classes are supported; unknown plants or non-plant photos will still be assigned to the closest of the 40 classes.
- **Medical disclaimer**: Predictions must never be used to determine edibility or medicinal safety.
- **Production hardening recommendations**:
  - Add API authentication and per-IP/user rate limiting (e.g., SlowAPI or reverse-proxy limits) before public deployment.
  - Enforce server-level request body size limits (`client_max_body_size` in Nginx / reverse proxy) in addition to FastAPI validation.
  - Serve strictly over HTTPS and restrict `CORS_ORIGINS` to production frontend origins only.
  - Use least-privilege database credentials and keep Row Level Security enabled on `public.plants`.
  - Add container/process memory limits and worker pool sizing for TensorFlow inference.
