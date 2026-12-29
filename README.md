# CropCast

**An AI-Based Crop Advisory System Integrating Field Imagery and Weather Forecasts**  
*B.Tech AI/ML Project Proposal (2026) — Aviral Sahu (25BAI10409), VIT Bhopal*

CropCast helps farmers decide **harvest, wait, protect, or recheck** using a single clear, explained action card in **Hindi and English**, combining:
- A crop **field profile** (crop, variety, sowing date, location, irrigation)
- A standing-crop **photo** validated with **OpenCV** quality checks and analyzed with **EfficientNet** transfer learning (growth stage & lodging)
- A **5-day local weather forecast** from **Open-Meteo** scored against per-crop deterministic thresholds
- A **rule-based decision engine** implementing the CropCast advisory flowchart (Figure 3)

## Repository Layout

```text
CropCast/
├── backend/   # FastAPI API, SQLAlchemy models (Supabase PostgreSQL), Open-Meteo, OpenCV, decision engine
├── ml/        # Local offline EfficientNet training & evaluation pipeline (RTX 4050 CUDA + AMP)
├── mobile/    # Flutter Android app (Hindi & English, camera capture, action card, photo diary)
└── web/       # Static landing page & safe GitHub Releases APK download page
```

## Tech Stack (100% Free-Tier Prototype)

| Layer | Technology |
| :--- | :--- |
| Mobile App | Flutter (Android `.apk` via GitHub Releases) |
| Web Page | Static HTML/CSS/JS (GitHub Pages) |
| Backend | FastAPI (Python 3.12), SQLAlchemy 2.0 |
| Database | Supabase PostgreSQL (SQLite fallback for local tests) |
| Photo Storage | Supabase Storage (private bucket + signed URLs; adapter pattern) |
| Weather | Open-Meteo API (free, no key required) |
| Vision / ML | OpenCV + PyTorch EfficientNet (local CUDA training on RTX 4050) |

## Quick Start (Phase 1 — Backend)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your Supabase DATABASE_URL and Storage keys (or leave default SQLite for local dev)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive API docs will be available at `http://localhost:8000/docs`.

## Build Phases (Complete!)

1. **Phase 1:** Project structure, Supabase schema, auth, consent, field profiles, storage adapter, crop rule seeds (`wheat`, `corn`, `pulses`).
2. **Phase 2:** Open-Meteo 5-day forecast client, alert thresholds, Figure 3 decision engine + unit tests.
3. **Phase 3:** OpenCV photo quality checker (blur, brightness/exposure, framing) with EN/HI retake prompts + JPEG compression.
4. **Phase 4:** Local offline EfficientNet pipeline (plot-wise split, AMP on RTX 4050 6 GB, Macro F1 & confusion matrix).
5. **Phase 5:** End-to-end `/fields/{id}/advisory` pipeline, maturity check follow-up, dated photo diary, privacy deletion.
6. **Phase 6:** Flutter Android app (Hindi & English, local caching, photo compression) + GitHub Pages download website.
7. **Phase 7:** Expert agreement evaluation (`backend/scripts/evaluate_expert_cases.py`), `backend/Dockerfile`, and free GitHub Actions CI/CD (`.github/workflows/` — automated tests, GitHub Pages deploy, and cloud Android `.apk` + `SHA256SUMS.txt` releases).

> **Important:** Weather and confidence thresholds in `backend/app/data/crop_rules.json` are starting prototype values and must be reviewed by an agriculture expert before field use.
