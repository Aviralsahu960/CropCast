<div align="center">

# CropCast

**One clear harvest action from your crop photo and local 5-day forecast.**

*A collaborative team project combining computer vision, local weather risk scoring, and simple bilingual guidance in **English** and **Hindi**.*

[![Website](https://img.shields.io/badge/Website-Live%20on%20GitHub%20Pages-1e6b38?style=for-the-badge&logo=githubpages&logoColor=white)](https://aviralsahu960.github.io/CropCast/)
[![Android APK](https://img.shields.io/badge/Android-Download%20v1.2.0-d49b1a?style=for-the-badge&logo=android&logoColor=white)](https://github.com/Aviralsahu960/CropCast/releases/download/v1.2.0/CropCast-v1.2.0.apk)
[![Live API](https://img.shields.io/badge/API-Live%20on%20Render-144b27?style=for-the-badge&logo=render&logoColor=white)](https://cropcast-8uev.onrender.com/docs)
[![Cost](https://img.shields.io/badge/Cost-100%25%20Free--Tier%20Stack-2e7d32?style=for-the-badge)](#tech-stack)

</div>

---

## Live Links

| Resource | Link | Description |
| :--- | :--- | :--- |
| **Website** | https://aviralsahu960.github.io/CropCast/ | Bilingual landing page, interactive decision preview, and verified APK download |
| **Android App** | [CropCast-v1.2.0.apk](https://github.com/Aviralsahu960/CropCast/releases/download/v1.2.0/CropCast-v1.2.0.apk) | Direct signed Android installer with animated splash & cloud backend pre-configured |
| **Live API Docs** | https://cropcast-8uev.onrender.com/docs | Interactive FastAPI documentation hosted on Render |
| **API Health** | https://cropcast-8uev.onrender.com/health | Live status check for the backend and storage configuration |

---

## What CropCast Does

CropCast helps farmers decide **harvest, wait, protect, or recheck** using a single clear, explained action card in **English & Hindi**:

- **Photo Quality Check** — OpenCV checks blur, brightness, and resolution, asking for a quick retake in EN/HI when unclear.
- **Dual AI Models (ONNX CPU)** — Lightweight EfficientNet models estimate **crop type / disease** and **growth stage / lodging**, running smoothly on free cloud CPU hosting.
- **Local 5-Day Forecast** — Automatic GPS lookup pulls live rain, wind, hail, and storm risk from Open-Meteo for the farmer's exact field.
- **Clear Explained Advice** — A deterministic rule engine merges stage, confidence, moisture honesty check, and weather alerts into **one actionable card**.
- **Crop Study Guide & Diary** — Built-in educational guide for Wheat, Corn, and Pulses plus a dated field photo diary with one-tap deletion.

---

## How Everything Connects

```mermaid
flowchart LR
    A["Farmer Phone<br/>(Flutter Android App)"] -->|Photo + GPS| B["FastAPI Backend<br/>(Render Docker)"]
    B --> C["OpenCV Quality Check"]
    C --> D["ONNX Models<br/>Crop/Disease + Stage"]
    B --> E["Open-Meteo<br/>5-Day Forecast"]
    D --> F["Decision Engine<br/>One Clear Action Card"]
    E --> F
    B --> G["Supabase<br/>PostgreSQL + Private Photos"]
    F -->|EN / HI Advice| A
```

---

## Supported Initial Crops

| Crop | Hindi | Rain Alert | Wind Alert | Primary Protection Goal |
| :--- | :--- | :---: | :---: | :--- |
| **Wheat** | गेहूं | `10 mm` | `28 km/h` | Lodging & grain shattering |
| **Corn / Maize** | मक्का | `15 mm` | `30 km/h` | Tall-stalk lodging & wet cob mould |
| **Pulses** | दलहन | `8 mm` | `25 km/h` | Pod-splitting risk |

> **Honest Prototype Note:** Weather and confidence thresholds in `backend/app/data/crop_rules.json` are starting prototype values and should be reviewed by an agriculture expert before real-world field decisions. Photos cannot measure grain moisture — CropCast always asks the farmer to confirm maturity before recommending harvest.

---

## Tech Stack

| Layer | Technology | Hosting |
| :--- | :--- | :--- |
| **Mobile App** | Flutter (Android `.apk`, EN/HI, GPS, Camera) | GitHub Releases (free) |
| **Download Page** | HTML5 / CSS3 / Canvas Nature UI | GitHub Pages (free) |
| **Backend API** | FastAPI (Python 3.12), SQLAlchemy 2.0 | Render Docker (free) |
| **ML Inference** | ONNX Runtime CPU (EfficientNet-B0 models) | Bundled in Docker |
| **ML Training** | PyTorch + CUDA AMP (offline local training) | Local GPU |
| **Database & Storage** | PostgreSQL + Private Photo Bucket | Supabase (free) |
| **Weather & Geocoding** | Open-Meteo API + reverse geocoding | Free, no key required |

---

## Repository Structure

```text
CropCast/
├── backend/              # FastAPI API, Supabase models, OpenCV, weather, decision engine
│   └── models/           # Lightweight exported ONNX models + metadata
├── ml/                   # Offline PyTorch training scripts & ONNX exporter
├── mobile/               # Flutter Android app (animated splash, nature UI, EN/HI)
├── web/                  # Animated farm download page (GitHub Pages)
├── .github/workflows/    # CI tests, GitHub Pages deploy, cloud APK release builds
└── Dockerfile            # Lightweight CPU container for Render / local Docker
```

---

## Quick Start (Local Development)

### Backend API
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Leave default SQLite for offline dev, or add Supabase credentials for cloud mode
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Interactive API docs open at **`http://localhost:8000/docs`**.

### Docker (Same Image Used on Render)
```powershell
docker build -t cropcast-api .
docker run --rm -p 7860:7860 --env-file backend/.env -e PORT=7860 cropcast-api
```

### Android App
Download the latest signed APK directly from **[GitHub Releases](https://github.com/Aviralsahu960/CropCast/releases/latest)** — it connects straight to the live cloud API out of the box.

---

## Privacy & Safety Safeguards

- **Explicit opt-in consent** before accessing GPS location or storing field photos.
- **Private cloud bucket** with short-lived signed URLs for crop photos.
- **One-tap deletion** for individual photos or entire farmer accounts.
- **SHA-256 verification** published alongside every official APK release.
- **Low-data uploads** compressed on-device (~150–250 KB) for weak rural networks.

---

<div align="center">

**Built with care by the CropCast Team**

</div>
