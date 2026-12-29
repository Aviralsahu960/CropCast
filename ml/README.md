# CropCast Local Offline ML Pipeline (Phase 4)

Tuned for your **NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM)** + **16 GB RAM** — trains **100% locally and offline** using PyTorch CUDA with mixed precision (`FP16 AMP`).

- **Model:** Multi-head `EfficientNet-B0` (or `B3`)
  - Growth stage head: `growing` | `nearly_ready` | `ready`
  - Lodging head: binary (`0` standing / `1` leaning or fallen)
- **Leak-free evaluation:** Strict **plot-wise split** (`prepare_splits.py`) ensures all weekly photos from the same `plot_id` stay in the same split (proposal Section 8 & Figure 4).
- **Target Metric (O1):** Macro F1 `>= 0.80` on **unseen plots**.

## 1. One-Time Setup (Online Once, Then Fully Offline)

```powershell
cd ml
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Install PyTorch WITH CUDA for RTX 4050:
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
```

Verify CUDA sees your RTX 4050:
```powershell
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

## 2. Prepare Your Dataset Manifest

Copy [manifest.example.csv](manifest.example.csv) to `data/manifest.csv` and list your weekly crop plot photos (`wheat`, `corn`, `pulses`).

```powershell
python prepare_splits.py --manifest data/manifest.csv --data-root data --out-dir data/splits --crop all
```
*(Pass `--crop wheat`, `--crop corn`, or `--crop pulses` to evaluate crop-by-crop as recommended in Section 8.)*

## 3. Train Offline on RTX 4050

```powershell
python train.py --splits-dir data/splits --data-root data --out-dir checkpoints --backbone efficientnet_b0 --image-size 224 --batch-size 32 --epochs 20
```

Outputs saved to `checkpoints/`:
- `best_model.pt` — automatically picked up by `backend/app/services/ml_inference.py`!
- `eval_report.json` — Accuracy, Macro F1, per-class metrics, and `meets_o1_target_0_80` flag.
- `confusion_matrix.png` — visual error analysis for your project report.

## 4. Predict on One Photo

```powershell
python predict.py --checkpoint checkpoints/best_model.pt --image data/raw/wheat/plot_01/week_10.jpg
```

> **Optional Kaggle Fallback:** If you ever want an overnight run with your laptop turned off, upload `model.py`, `prepare_splits.py`, and `train.py` unchanged to a Kaggle Notebook and click **Save & Run All (Commit)**.
